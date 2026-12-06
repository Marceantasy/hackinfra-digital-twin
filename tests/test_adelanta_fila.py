"""Decisión 0027: la emergencia con la prioridad del cruce pasa al frente de la fila de su acceso."""
import sim.engine as eng
from sim.engine import Edge, Signal, Simulation


def _cruce():
    # a→b con semáforo en n1: verde natural solo O-P por un tramo corto del ciclo
    edges = [Edge("a", "n0", "n1", 300, 1, 50), Edge("b", "n1", "n2", 300, 1, 50),
             Edge("c", "m0", "n1", 300, 1, 50), Edge("d", "n1", "m2", 300, 1, 50)]
    sig = Signal("n1", 120, [(15, {("a", "b")}), (105, {("c", "d")})])
    return Simulation(edges, {"n1": sig})


def _cruza(sim, vid, eid):
    return next(t1 for e, _, t1 in sim.vehicles[vid].edge_log if e == eid)


def _correr(activo):
    old = eng.EMERGENCY_OVERTAKES_QUEUE
    eng.EMERGENCY_OVERTAKES_QUEUE = activo
    try:
        sim = _cruce()
        # otra emergencia tiene el cruce por el acceso `c`: los autos de `a` se acumulan en la fila
        sim.add_vehicle(["c", "d"], t=30, special="ambulancia", priority=True)
        autos = [sim.add_vehicle(["a", "b"], t=20 + i) for i in range(8)]
        # llega detrás de la fila, justo cuando el cruce pasa a ella (recibe la prioridad al liberarse)
        amb = sim.add_vehicle(["a", "b"], t=34, special="ambulancia", priority=True)
        sim.run(400)
        assert sim.vehicles[amb].t_end is not None and all(sim.vehicles[a].t_end is not None for a in autos)
        return sim, amb, autos
    finally:
        eng.EMERGENCY_OVERTAKES_QUEUE = old


def test_la_ambulancia_pasa_antes_que_los_autos_de_la_fila():
    sim, amb, autos = _correr(True)
    t_amb = _cruza(sim, amb, "a")
    assert sum(_cruza(sim, a, "a") < t_amb for a in autos) <= 1, "a lo más el que ya estaba cruzando"


def test_sin_el_cambio_espera_a_los_autos_y_con_el_cambio_no():
    sim0, amb0, _ = _correr(False)
    sim1, amb1, _ = _correr(True)
    d0 = sim0.vehicles[amb0].t_end - sim0.vehicles[amb0].t_spawn
    d1 = sim1.vehicles[amb1].t_end - sim1.vehicles[amb1].t_spawn
    assert d1 < d0 - 5.0, f"con adelantamiento {d1:.1f} s vs sin {d0:.1f} s"


def test_una_emergencia_no_adelanta_a_otra_de_su_misma_cuadra():
    sim = _cruce()
    a1 = sim.add_vehicle(["a", "b"], t=20, special="ambulancia", priority=True)
    for i in range(5):
        sim.add_vehicle(["a", "b"], t=21 + i)
    a2 = sim.add_vehicle(["a", "b"], t=27, special="ambulancia", priority=True)
    sim.run(400)
    assert _cruza(sim, a1, "a") <= _cruza(sim, a2, "a")
    assert sim.preempt == {} and not sim._prio_wait


def test_los_autos_adelantados_no_pierden_el_verde_forzado():
    """Al cruzar la ambulancia, el verde pasa a los autos que adelantó: no esperan un ciclo entero (0027)."""
    sim, amb, autos = _correr(True)
    t_amb = _cruza(sim, amb, "a")
    ultimo = max(_cruza(sim, a, "a") for a in autos)
    assert ultimo - t_amb < 30.0, f"el último auto cruzó {ultimo - t_amb:.1f} s después: perdió el verde forzado"
    assert sim.preempt == {} and not sim._prio_wait and not sim._yielded
