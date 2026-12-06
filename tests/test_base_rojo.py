"""Decisión 0028: la base realista, la emergencia cruza en rojo tras una pausa."""
from sim.engine import Edge, Signal, Simulation


def _cruce():
    # a→b con semáforo en n1: a→b tiene verde 15 s de cada ciclo de 120 s (rojo de 15 a 120). El arco `a` tarda 21,6 s
    edges = [Edge("a", "n0", "n1", 300, 1, 50), Edge("b", "n1", "n2", 300, 1, 50),
             Edge("c", "m0", "n1", 300, 1, 50), Edge("d", "n1", "m2", 300, 1, 50)]
    return Simulation(edges, {"n1": Signal("n1", 120, [(15, {("a", "b")}), (105, {("c", "d")})])})


def _cruza(sim, vid, eid="a"):
    return next(t1 for e, _, t1 in sim.vehicles[vid].edge_log if e == eid)


def _llega_en_rojo(**kw):
    sim = _cruce()
    # sale en t=0: llega a la línea en t=21,6, ya en rojo hasta t=120
    vid = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", **kw)
    sim.run(400)
    return sim, vid


def test_respeta_el_rojo_por_defecto():
    sim, v = _llega_en_rojo()
    assert _cruza(sim, v) >= 120 - 1e-6, "sin red_run espera al verde del ciclo siguiente"


def test_cruza_en_rojo_tras_la_pausa():
    sim, v = _llega_en_rojo(red_run=8.0)
    veh = sim.vehicles[v]
    assert abs(_cruza(sim, v) - (21.6 + 8.0)) < 1e-6, "cruza tras la pausa, sin esperar el verde"
    assert veh.stops == 1 and veh.t_end is not None


def test_la_pausa_se_mide_desde_la_linea_de_detencion():
    s8, v8 = _llega_en_rojo(red_run=8.0)
    s20, v20 = _llega_en_rojo(red_run=20.0)
    assert abs((_cruza(s20, v20) - _cruza(s8, v8)) - 12.0) < 1e-6


def test_si_el_verde_llega_antes_que_la_pausa_cruza_con_el_verde():
    sim = _cruce()
    v = sim.add_vehicle(["a", "b"], t=90, special="ambulancia", red_run=60.0)  # llega en 111,6; el verde vuelve en 120
    sim.run(400)
    assert 120 - 1e-6 <= _cruza(sim, v) < 125  # cruza con el verde, no espera los 60 s


def test_pasa_al_frente_de_la_fila_pero_no_adelanta_a_otra_emergencia():
    sim = _cruce()
    autos = [sim.add_vehicle(["a", "b"], t=i) for i in range(6)]
    v = sim.add_vehicle(["a", "b"], t=8, special="ambulancia", red_run=8.0)
    sim.run(500)
    assert sum(_cruza(sim, a) < _cruza(sim, v) for a in autos) == 0 and _cruza(sim, v) < 60


def test_no_cambia_a_los_demas_autos_en_el_rojo():
    sim = _cruce()
    auto = sim.add_vehicle(["a", "b"], t=0)
    sim.run(400)
    assert _cruza(sim, auto) >= 120 - 1e-6  # un auto normal sigue esperando el verde


def test_estrategia_base_rojo_registrada():
    from sim.emergency import PRIORITY, STRATEGIES_READY, STRATEGY_RED_RUN
    assert "base_rojo" in STRATEGIES_READY and "base_rojo" not in PRIORITY and STRATEGY_RED_RUN["base_rojo"] > 0
