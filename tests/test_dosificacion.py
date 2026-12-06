"""Dosificación móvil: la ambulancia futura corta con anticipación las entradas hacia la ruta."""
import math

import pytest

from sim.engine import DOSE_MAX_S, Edge, Signal, Simulation

ROUTE = ["a", "b", "c", "d"]  # n0 → n1 → n2 → n3 → n4


def _net(length: float = 700) -> tuple[list[Edge], dict[str, Signal]]:
    edges = [Edge("a", "n0", "n1", length, 1, 50), Edge("b", "n1", "n2", length, 1, 50),
             Edge("c", "n2", "n3", length, 1, 50), Edge("d", "n3", "n4", length, 1, 50),
             # calle lateral que llega al cruce n3 pasando por el semáforo m1, y cruce directo en n3
             Edge("l2", "m2", "m1", 140, 1, 50), Edge("l1", "m1", "n3", 140, 1, 50),
             Edge("x", "n3", "p0", 140, 1, 50), Edge("y", "m1", "p1", 140, 1, 50)]
    green = lambda n, movs: Signal(n, 100, [(100, movs)])  # siempre verde: solo actúa la dosificación
    signals = {"n3": green("n3", {("c", "d"), ("l1", "d"), ("l1", "x")}),
               "m1": green("m1", {("l2", "l1"), ("l2", "y")})}
    return edges, signals


FULL = (1.0, float("inf"))  # corte total, sin decaimiento


def _sim(dose, length: float = 700) -> Simulation:
    sim = Simulation(*_net(length))
    sim.add_vehicle(ROUTE, t=0, special="ambulancia", vid="amb", dose=dose)
    return sim


def test_k_define_cuando_se_corta():
    sim = _sim((1, 0) + FULL)
    sim.run(1)
    assert not sim.dosed, "n3 es el tercer cruce: con k=1 todavía no se corta"
    sim = _sim((3, 0) + FULL)
    sim.run(1)
    assert set(sim.dosed) == {("l1", "d")}, "corta solo el viraje hacia la ruta; el cruce hacia x sigue"


def test_r_expande_aguas_arriba():
    sim = _sim((3, 1) + FULL)
    sim.run(1)
    assert set(sim.dosed) == {("l1", "d"), ("l2", "l1")}, "en m1 corta lo que va hacia la ruta, no hacia y"


def test_se_libera_cuando_pasa_la_emergencia():
    sim = _sim((3, 1) + FULL, length=140)  # la emergencia cruza n3 a los ~30 s
    side = sim.add_vehicle(["l1", "d"], t=0)
    sim.run(600)
    left_l1 = sim.vehicles[side].edge_log[0][2]
    assert left_l1 == pytest.approx(3 * 140 / (50 / 3.6), abs=0.01)
    assert left_l1 < DOSE_MAX_S
    assert not sim.dosed


def test_rojo_maximo():
    sim = _sim((3, 0) + FULL)
    side = sim.add_vehicle(["l1", "d"], t=0)
    sim.run(600)
    assert sim.vehicles[side].edge_log[0][2] == pytest.approx(min(DOSE_MAX_S, 3 * 700 / (50 / 3.6)), abs=0.01)


def test_sin_dosificacion_no_cambia_nada():
    sim = _sim(None)
    side = sim.add_vehicle(["l1", "d"], t=0)
    sim.run(600)
    assert not sim.dose_log
    assert sim.vehicles[side].edge_log[0][2] == pytest.approx(140 / (50 / 3.6), abs=0.01)


def test_decae_exponencialmente_con_la_distancia():
    sim = _sim((3, 1, 0.8, 2.0))
    sim.run(1)
    assert sim.dosed[("l1", "d")][2] == pytest.approx(0.8)
    assert sim.dosed[("l2", "l1")][2] == pytest.approx(0.8 * math.exp(-0.5))


def test_corte_parcial_deja_pasar_al_inicio_del_verde():
    sim = _sim((3, 0, 0.8, 2.0))  # verde de 100 s: quedan útiles los primeros 20 s
    early = sim.add_vehicle(["l1", "d"], t=0)
    late = sim.add_vehicle(["l1", "d"], t=30)
    sim.run(600)
    assert sim.vehicles[early].edge_log[0][2] < 20
    assert sim.vehicles[late].edge_log[0][2] == pytest.approx(100, abs=0.01), "espera al siguiente verde"


def test_compensacion_alarga_el_verde_y_frena_al_otro_acceso():
    edges = [Edge("a", "m0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 140, 1, 50),
             Edge("c", "m1", "n1", 140, 1, 50), Edge("d", "n1", "n3", 140, 1, 50)]
    sig = Signal("n1", 100, [(40, {("a", "b")}), (60, {("c", "d")})])
    sim = Simulation(edges, {"n1": sig})
    sim.dose_compensation = True
    sim.dosed[("a", "b")] = ("amb", 0, 0.5, 0.0)
    sim.run(30)
    sim._undose(("a", "b"))  # compensa 30 s: el verde de `a` se alarga de 40 a 60 s en el ciclo siguiente
    sim.comp["n1"]["a"] = (0.5, 200.0)
    car = sim.add_vehicle(["a", "b"], t=40)  # llega a la línea en rojo (t≈50), dentro de la extensión
    other = sim.add_vehicle(["c", "d"], t=35)  # verde normal desde t=40, pero espera la extensión
    sim.run(400)
    assert sim.vehicles[car].edge_log[0][2] == pytest.approx(40 + 140 / (50 / 3.6), abs=0.01)
    assert sim.vehicles[other].edge_log[0][2] == pytest.approx(60, abs=0.01)  # sin todo rojo en este cruce


def _cruce():
    edges = [Edge("a", "m0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 700, 1, 50),
             Edge("c", "m1", "n1", 140, 1, 50), Edge("d", "n1", "n3", 140, 1, 50)]
    return edges, Signal("n1", 100, [(40, {("a", "b")}), (60, {("c", "d")})])


def test_vaciado_alarga_el_verde_de_la_ruta():
    edges, sig = _cruce()
    sim = Simulation(edges, {"n1": sig})
    sim.add_vehicle(["a", "b"], t=40, special="ambulancia", vid="amb", flush=(1, 0.5))  # extensión 40-60 s
    late = sim.add_vehicle(["a", "b"], t=35)  # llega a la línea a los ~45 s, con el verde ya terminado en 40
    sim.run(400)
    assert sim.vehicles[late].edge_log[0][2] == pytest.approx(35 + 140 / (50 / 3.6), abs=0.01)
    assert not sim.flushed


def test_vaciado_respeta_el_verde_minimo_de_la_transversal():
    edges, sig = _cruce()
    sim = Simulation(edges, {"n1": sig})
    sim.dose_compensation = False
    sim.flushed["n1"] = ("x", "a", 0, 0.0)
    sim._compensate(("a", "b"), 5.0, 90.0)  # extensión exagerada
    side = sim.add_vehicle(["c", "d"], t=35)
    sim.run(400)
    assert sim.vehicles[side].edge_log[0][2] <= 100 - 7 + 0.01


def test_la_extension_conserva_el_despeje():
    edges, _ = _cruce()
    sig = Signal("n1", 100, [(40, {("a", "b")}), (5, set()), (50, {("c", "d")}), (5, set())])
    sim = Simulation(edges, {"n1": sig})
    sim.dose_compensation = False
    sim._compensate(("a", "b"), 0.5, 90.0)  # 20 s más: verde hasta 60, despeje hasta 65
    side = sim.add_vehicle(["c", "d"], t=35)
    sim.run(400)
    assert sim.vehicles[side].edge_log[0][2] == pytest.approx(65, abs=0.01)


def test_estrategia_prioridad_vaciado_en_escenario():
    from sim.emergency import run_trip
    from sim.scenario import ROOT, build_scenario

    sc = build_scenario(ROOT / "data" / "mock", demand_mult=1.5, horizon_s=3600, seed=42)
    sc.sim.run(600)
    prio = run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n10", "n12", "prioridad")
    vac = run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n10", "n12", "prioridad_vaciado")
    assert vac["route"] == prio["route"]
    assert vac["t_real_s"] is not None and vac["delay_s"] <= prio["delay_s"] + 1e-6
    assert vac["preempted_signals"]


def test_la_extension_solo_deja_pasar_los_movimientos_de_la_fase_alargada():
    """Un acceso con dos fases (a→b en la 1ª, a→e en la 3ª): el alargue de la 1ª no libera a→e."""
    edges = [Edge("a", "m0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 700, 1, 50),
             Edge("c", "m1", "n1", 140, 1, 50), Edge("d", "n1", "n3", 140, 1, 50),
             Edge("e", "n1", "n4", 140, 1, 50)]
    sig = Signal("n1", 100, [(40, {("a", "b")}), (30, {("c", "d")}), (30, {("a", "e")})])
    sim = Simulation(edges, {"n1": sig})
    sim.dose_compensation = False
    sim._compensate(("a", "b"), 0.5, 90.0)  # 20 s más para a→b: verde hasta 60
    left = sim.add_vehicle(["a", "e"], t=35)  # llega a la línea a ~45 s: a→e no tiene verde hasta el 70
    sim.run(400)
    assert sim.vehicles[left].edge_log[0][2] >= 70 - 0.01


# ---------- vaciado adaptativo ----------
def test_phase_elapsed():
    sig = Signal("n1", 100, [(40, {("a", "b")}), (5, set()), (50, {("c", "d")}), (5, set())])
    assert sig.phase_elapsed(0) == pytest.approx(0, abs=1e-6)
    assert sig.phase_elapsed(12) == pytest.approx(12)
    assert sig.phase_elapsed(60) == pytest.approx(15)  # fase 3 empezó en 45
    assert sig.phase_elapsed(97) == pytest.approx(2, abs=1e-6)  # el despeje también es una fase


def test_adaptativo_adelanta_el_verde_si_llega_en_rojo():
    edges, sig = _cruce()  # a→b verde 0-40; c→d 40-100; a mide 140 m (10 s a velocidad libre)
    sim = Simulation(edges, {"n1": sig})
    sim.add_vehicle(["a", "b"], t=50, special="ambulancia", vid="amb", priority=True, adapt=0.0)
    sim.run(400)
    # llega a la línea a los 60 s: el verde forzado empieza a los 60 y cruza sin detenerse
    assert sim.vehicles["amb"].edge_log[0][2] == pytest.approx(60.08, abs=0.01)
    assert sim.vehicles["amb"].stops == 0


def test_sin_adaptativo_espera_el_rojo():
    edges, sig = _cruce()
    sim = Simulation(edges, {"n1": sig})
    sim.add_vehicle(["a", "b"], t=50, special="ambulancia", vid="amb")
    sim.run(400)
    assert sim.vehicles["amb"].edge_log[0][2] == pytest.approx(100, abs=0.01)


def test_adaptativo_no_corta_a_nadie_si_el_verde_natural_alcanza():
    edges, sig = _cruce()
    sim = Simulation(edges, {"n1": sig})
    other = sim.add_vehicle(["c", "d"], t=35)  # llega a las 45, verde de c→d
    sim.add_vehicle(["a", "b"], t=10, special="ambulancia", vid="amb", priority=True, adapt=3.0)  # llega a los 20: verde
    sim.run(400)
    assert not sim.preempt_log, "el verde natural ya cubre la llegada: no se fuerza nada"
    assert sim.vehicles[other].edge_log[0][2] == pytest.approx(45.08, abs=0.01)


def test_adaptativo_la_fila_adelanta_mas_el_verde():
    edges, sig = _cruce()
    sim = Simulation(edges, {"n1": sig})
    for _ in range(4):  # fila de 4 autos en el acceso, en rojo
        sim.add_vehicle(["a", "b"], t=42)
    sim.add_vehicle(["a", "b"], t=50, special="ambulancia", vid="amb", priority=True, adapt=0.0)
    sim.run(400)
    # sin fila el verde forzado empezaría a los 60 s; con 4 autos delante (8 s de descarga) se adelanta: la
    # emergencia nace a los 50 s, así que el verde llega a los 54 (50 + 4 s de despeje) y la fila sale primero
    assert sim.preempt_log and sim.preempt_log[0][1] == pytest.approx(54, abs=0.2)
    assert sim.vehicles["amb"].edge_log[0][2] == pytest.approx(62, abs=0.2)
