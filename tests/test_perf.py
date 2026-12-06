"""Optimización de la simulación en vivo: copia rápida equivalente a deepcopy y purga de vehículos terminados."""
import copy

import pytest

from sim.emergency import run_trip
from sim.engine import Signal
from sim.scenario import ROOT, build_scenario, summary

MOCK = ROOT / "data" / "mock"


def _state(sim):
    return ({v: (x.t_end, x.idx, x.stops, tuple(x.edge_log)) for v, x in sim.vehicles.items()},
            {e: (tuple(x.queue), x.count) for e, x in sim.edges.items()}, summary(sim))


def test_copia_rapida_equivale_a_deepcopy():
    sc = build_scenario(MOCK, demand_mult=1.5, horizon_s=1800, seed=7)
    sc.sim.run(600)
    fast, deep = sc.sim.copy(), copy.deepcopy(sc.sim)
    fast.run(1800)
    deep.run(1800)
    assert _state(fast) == _state(deep)
    assert fast.rng.random() == deep.rng.random(), "el RNG también queda en el mismo estado"


def test_copia_rapida_es_independiente():
    sc = build_scenario(MOCK, demand_mult=1.5, horizon_s=1800, seed=7)
    sc.sim.run(600)
    before = _state(sc.sim)
    c = sc.sim.copy()
    old = sc.sim.signals["n11"]
    c.signals["n11"] = Signal("n11", old.cycle_s, old.phases, old.offset_s + 30)  # estrategia distinta en la copia
    c.add_vehicle(sc.router.route("n00", "n22"), special="ambulancia", vid="amb", priority=True)
    c.run(1800)
    assert _state(sc.sim) == before, "el original no cambia"
    assert sc.sim.signals["n11"] is not c.signals["n11"]
    # los vehículos ya terminados se comparten (no cambian más); los activos se copian
    done = sc.sim.completed[0]
    assert c.vehicles[done] is sc.sim.vehicles[done]
    active = next(v for v, x in sc.sim.vehicles.items() if x.t_end is None)
    assert c.vehicles[active] is not sc.sim.vehicles[active]


def test_purga_no_cambia_resultados_y_acota_memoria():
    a = build_scenario(MOCK, demand_mult=1.0, horizon_s=3600, seed=3)
    b = build_scenario(MOCK, demand_mult=1.0, horizon_s=3600, seed=3)
    b.sim.purge_completed_s = 120
    for t in range(300, 3601, 300):
        a.sim.run(t)
        b.sim.run(t)
        assert summary(a.sim) == summary(b.sim)
    assert b.sim.n_purged > 0
    assert len(b.sim.vehicles) < len(a.sim.vehicles) / 2


def test_trip_igual_con_purga():
    a = build_scenario(MOCK, demand_mult=1.5, horizon_s=3600, seed=5)
    b = build_scenario(MOCK, demand_mult=1.5, horizon_s=3600, seed=5)
    b.sim.purge_completed_s = 60
    a.sim.run(1500)
    b.sim.run(1500)
    for st in ("base", "prioridad", "ruteo"):
        ra = run_trip(a.sim, a.net, a.router, "ambulancia", "n00", "n22", st, vid="x")
        rb = run_trip(b.sim, b.net, b.router, "ambulancia", "n00", "n22", st, vid="x")
        assert ra == rb


@pytest.mark.parametrize("purge", [None, 300])
def test_purga_compatible_con_inyeccion(purge):
    sc = build_scenario(MOCK, demand_mult=1.0, horizon_s=3600, seed=2)
    sc.sim.purge_completed_s = purge
    sc.sim.run(900)
    r = run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n00", "n22", "base", vid="amb")
    assert r["t_real_s"] > 0


def test_espera_en_origen_sin_reintentos_y_en_orden():
    from sim.engine import Edge, Simulation
    # origen 'a' de 2 autos de capacidad, bloqueado por un rojo de 300 s en n1
    edges = [Edge("a", "n0", "n1", 14, 1, 50), Edge("b", "n1", "n2", 140, 1, 50)]
    sim = Simulation(edges, {"n1": Signal("n1", 600, [(300, set()), (300, {("a", "b")})])})
    ids = [sim.add_vehicle(["a", "b"], t=k * 0.1) for k in range(20)]
    sim.run(299)
    assert len(sim._events) < 10, "los que esperan fuera no generan eventos periódicos"
    assert list(sim.edges["a"].origin_queue) == ids[2:]
    sim.run(2000)
    enters = [sim.vehicles[v].t_enter for v in ids]
    assert enters == sorted(enters), "entran en orden de llegada"
    assert len(sim.completed) == 20
