"""Tolerancia a errores de la hora estimada (Fase 4b, B2; decisión 0022).

`Simulation.eta_error_s` = ETA estimada − ETA real: negativo = la emergencia llega tarde; positivo = llega antes.
Corredor O-P con dos semáforos (45/45 s) y tráfico transversal constante; se barren 15 fases del ciclo.
"""
import statistics

import pytest

from sim import engine
from sim.engine import ADAPT_LATE_S, ADAPT_MAX_S, PREEMPT_CLEAR_S, Edge, Signal, Simulation

FASES = [100 + o for o in range(0, 90, 6)]


def _corredor(err: float, t_amb: float, largo: float) -> tuple[float, float, float]:
    """(demora de la ambulancia, demora total de las transversales, máx. duración de un verde forzado)."""
    E = [Edge("a", "n0", "n1", largo, 1, 50), Edge("b", "n1", "n2", largo, 1, 50), Edge("c", "n2", "n3", largo, 1, 50),
         Edge("x1", "m0", "n1", 300, 1, 50), Edge("y1", "n1", "m1", 300, 1, 50),
         Edge("x2", "k0", "n2", 300, 1, 50), Edge("y2", "n2", "k1", 300, 1, 50)]
    S = {"n1": Signal("n1", 90, [(45, {("a", "b")}), (45, {("x1", "y1")})]),
         "n2": Signal("n2", 90, [(45, {("b", "c")}), (45, {("x2", "y2")})])}
    sim = Simulation(E, S, seed=1)
    sim.eta_error_s = err
    side = []
    for k in range(60):
        side.append(sim.add_vehicle(["x1", "y1"], t=k * 5.0))
        side.append(sim.add_vehicle(["x2", "y2"], t=k * 5.0 + 2))
    for k in range(25):
        sim.add_vehicle(["a", "b", "c"], t=k * 11.0)
    amb = sim.add_vehicle(["a", "b", "c"], t=t_amb, special="ambulancia", priority=True, adapt=9.0)
    sim.run(900)
    v = sim.vehicles[amb]
    free = sum(sim.edges[e].free_time_s for e in ("a", "b", "c"))
    side_delay = sum(sim.vehicles[s].t_end - sim.vehicles[s].t_spawn
                     - sum(sim.edges[e].free_time_s for e in sim.vehicles[s].route) for s in side)
    longest = max((b - a for _, a, b in sim.preempt_log), default=0.0)
    return v.t_end - v.t_spawn - free, side_delay, longest


@pytest.mark.parametrize("largo", [400, 800])
@pytest.mark.parametrize("err", [-40, -20])
def test_llega_tarde_no_pierde_el_verde(err, largo):
    """La extensión hasta ETA + ADAPT_LATE_S evita que el verde venza antes de que llegue (L=800, −40: 9 s → 0,3 s)."""
    demoras = [_corredor(err, t, largo)[0] for t in FASES]
    assert max(demoras) <= PREEMPT_CLEAR_S + 5, f"demora máxima {max(demoras):.1f} s"


@pytest.mark.parametrize("largo,err,tope", [(400, 20, PREEMPT_CLEAR_S + 5), (800, 20, PREEMPT_CLEAR_S + 5),
                                            (400, 40, PREEMPT_CLEAR_S + 5), (800, 40, 15)])
def test_llega_antes_cae_en_la_prioridad_normal(err, largo, tope):
    """Sin la prioridad al llegar la demora media era 23 s (L=400) y 38 s (L=800, +40); ahora ≈ despeje + fila.
    Criterio del plan (±20 s): demora media ≤ despeje + 5 s. Con +40 s en el corredor largo se mide ≈ 12 s."""
    demoras = [_corredor(err, t, largo)[0] for t in FASES]
    assert statistics.mean(demoras) <= tope, f"demora media {statistics.mean(demoras):.1f} s"
    assert max(demoras) <= 20, f"demora máxima {max(demoras):.1f} s"


def test_el_verde_forzado_tiene_tope():
    for err in (-40, 0, 20):
        for t in FASES[::3]:
            assert _corredor(err, t, 800)[2] <= ADAPT_MAX_S + ADAPT_LATE_S + 1.0


def test_llegar_tarde_cuesta_a_las_transversales_pero_acotado():
    """El costo de equivocarse existe (verde puesto sin nadie cruzando) y se mide: ya no crece sin límite."""
    base = sum(_corredor(0, t, 800)[1] for t in FASES)
    tarde = sum(_corredor(-20, t, 800)[1] for t in FASES)
    muy_tarde = sum(_corredor(-120, t, 800)[1] for t in FASES)
    assert tarde > base
    assert muy_tarde < 3 * tarde


def test_expire_viejo_no_suelta_un_verde_nuevo():
    """Observación 1 del critic (PR #36): el vencimiento de una concesión anterior no toca la vigente."""
    sim = Simulation([Edge("a", "n0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 140, 1, 50)],
                     {"n1": Signal("n1", 90, [(60, {("c", "d")}), (30, {("a", "b")})])})
    sim.edges["c"] = Edge("c", "m0", "n1", 140, 1, 50)
    amb = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True, adapt=3.0)
    sim.run(0.5)
    sim.preempt["n1"] = ("a", 30.0, amb)  # concesión vigente: empezó en t=30
    sim._on_adapt_expire(amb, 0, 10.0)    # vencimiento de una concesión anterior (start=10)
    assert sim.preempt["n1"][2] == amb, "el expire viejo no debe soltar el verde vigente"
    sim._on_adapt_expire(amb, 0, 30.0)    # el de la vigente sí
    assert "n1" not in sim.preempt


def test_recuperar_el_cruce_con_verde_anticipado_respeta_su_hora():
    """Observación 2: al liberarse el cruce, quien tiene `adapt` y aún va lejos no recibe verde de inmediato."""
    E = [Edge("a", "n0", "n1", 1400, 1, 50), Edge("b", "n1", "n2", 140, 1, 50),
         Edge("c", "m0", "n1", 140, 1, 50), Edge("d", "n1", "m2", 140, 1, 50)]
    sim = Simulation(E, {"n1": Signal("n1", 90, [(60, {("c", "d")}), (30, {("a", "b")})])})
    lejana = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True, adapt=3.0)  # llega ~t=100
    sim.add_vehicle(["c", "d"], t=1, special="ambulancia", priority=True)
    sim.run(2)
    assert sim.preempt["n1"][0] == "c"
    sim._prio_wait["n1"] = [(lejana, 0)]  # la lejana había pedido y quedó esperando
    sim._release_preempt("n1")
    assert "n1" not in sim.preempt, "aún falta mucho para su hora: no se le da el cruce ahora"
    sim.run(400)
    t_ini = [a for n, a, _ in sim.preempt_log if n == "n1" and a > 50]
    assert t_ini and min(t_ini) > 80, "el verde anticipado empieza cerca de su hora (≈ ETA − fila − margen − despeje)"
    assert sim.vehicles[lejana].t_end is not None
