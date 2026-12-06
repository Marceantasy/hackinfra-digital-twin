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


def test_expire_viejo_no_suelta_un_verde_nuevo(monkeypatch):
    """Observación 1 del critic (PR #36): el vencimiento de una concesión anterior no toca la vigente."""
    monkeypatch.setattr(engine, "ADAPT_PROGRESS", False)  # prueba el vencimiento fijo; el de progreso está en test_verde_por_progreso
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


def _verde_en_fila(monkeypatch):
    """Ambulancia en fila (2 autos delante) con un verde forzado vigente desde t=0, con la revisión de progreso activa."""
    from collections import deque
    monkeypatch.setattr(engine, "ADAPT_PROGRESS", True)
    sim = Simulation([Edge("a", "n0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 140, 1, 50)],
                     {"n1": Signal("n1", 90, [(60, {("c", "d")}), (30, {("a", "b")})])})
    c1, c2 = sim.add_vehicle(["a", "b"], t=0), sim.add_vehicle(["a", "b"], t=0)
    amb = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True, adapt=3.0)
    sim.run(0.5)
    veh = sim.vehicles[amb]
    veh.queued = True
    sim.edges["a"].queue = deque([c1, c2, amb])
    sim.preempt["n1"] = ("a", 0.0, amb)
    sim._adapt_prog[(amb, 0)] = (sim._adapt_pos(veh), 0.0)
    return sim, amb, c1


def test_verde_por_progreso_se_sostiene_mientras_la_fila_avanza(monkeypatch):
    sim, amb, c1 = _verde_en_fila(monkeypatch)
    sim.t = 25.0
    sim._on_adapt_expire(amb, 0, 0.0)
    assert sim.preempt["n1"][2] == amb, "lleva 25 s sin avanzar: aún no llega al límite de estancamiento"
    sim.edges["a"].queue.remove(c1)  # sale uno: la ambulancia avanzó un puesto
    sim.t = 45.0
    sim._on_adapt_expire(amb, 0, 0.0)
    assert sim.preempt["n1"][2] == amb, "avanzó a los 45 s: el reloj de estancamiento se reinicia"
    sim.t = 70.0
    sim._on_adapt_expire(amb, 0, 0.0)
    assert sim.preempt["n1"][2] == amb, "25 s desde el último avance"


def test_verde_por_progreso_se_suelta_si_se_estanca_o_llega_al_tope(monkeypatch):
    sim, amb, _ = _verde_en_fila(monkeypatch)
    sim.t = engine.ADAPT_STALL_S + 1.0
    sim._on_adapt_expire(amb, 0, 0.0)
    assert "n1" not in sim.preempt, "sin avanzar más que ADAPT_STALL_S ⇒ se suelta"
    sim, amb, c1 = _verde_en_fila(monkeypatch)
    paso = iter(range(10_000))
    monkeypatch.setattr(sim, "_adapt_pos", lambda veh: next(paso))  # la posición cambia en cada revisión: siempre avanza
    for t in range(10, int(engine.ADAPT_CAP_S) + 20, 10):
        sim.t = float(t)
        sim._on_adapt_expire(amb, 0, 0.0)
        if "n1" not in sim.preempt:
            break
    assert "n1" not in sim.preempt and sim.t >= engine.ADAPT_CAP_S, "el tope absoluto corta aunque avance"
