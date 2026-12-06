"""Tests de la Fase 3: tipos de emergencia, ruteo A*, medición del viaje y determinismo."""
import pytest

from sim.demand import Router
from sim.emergency import TripError, astar_route, run_trip
from sim.engine import Edge, Signal, Simulation
from sim.network import Network
from sim.scenario import ROOT, build_scenario

MOCK = ROOT / "data" / "mock"


def test_bomberos_ocupa_doble_espacio():
    # b almacena 2 unidades: cabe 1 carro de bomberos o 2 autos
    edges = [Edge("a", "n0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 14, 1, 50),
             Edge("c", "n2", "n3", 140, 1, 50)]
    sim = Simulation(edges, {"n2": Signal("n2", 1000, [(999, set()), (1, {("b", "c")})])})
    sim.gridlock_release_s = None  # se prueba la capacidad, sin la regla anti-bloqueo
    f = sim.add_vehicle(["a", "b", "c"], t=0, special="bomberos", units=2)
    car = sim.add_vehicle(["a", "b", "c"], t=1)
    sim.run(200)
    assert sim.vehicles[f].idx == 1 and sim.edges["b"].count == 2
    assert sim.vehicles[car].idx == 0, "el auto no cabe detrás del carro de bomberos"


def _diamond() -> tuple[Simulation, Network]:
    """o → A → d (más corto) y o → B → d (un poco más largo). Con A congestionado, A* elige B."""
    xy = {"o": (0.0, 0.0), "A": (0.001, 0.001), "B": (0.001, -0.001), "d": (0.002, 0.0), "z": (0.003, 0.001), "x": (0.004, 0.001)}
    specs = [("oA", "o", "A", 150), ("Ad", "A", "d", 150), ("oB", "o", "B", 170), ("Bd", "B", "d", 170),
             ("Az", "A", "z", 150), ("zx", "z", "x", 150)]
    edges = {i: Edge(i, u, v, L, 1, 50) for i, u, v, L in specs}
    net = Network(edges, {i: [xy[u], xy[v]] for i, u, v, _ in specs},
                  {i: [0.0, float(L)] for i, _, _, L in specs}, xy, {n: "none" for n in xy})
    for e in edges.values():
        net.out_edges.setdefault(e.u, []).append(e.id)
        net.in_edges.setdefault(e.v, []).append(e.id)
    # z con rojo largo (500 s) para Az→zx: la fila llena Az y se derrama (spillback) sobre oA
    sim = Simulation(list(edges.values()), {"z": Signal("z", 600, [(500, set()), (100, {("Az", "zx")})])})
    return sim, net


def test_astar_esquiva_congestion_y_estatico_no():
    sim, net = _diamond()
    router = Router(net)
    assert router.route("o", "d") == ["oA", "Ad"]
    assert astar_route(sim, net, "o", "d") == ["oA", "Ad"], "sin congestión, A* = ruta corta"
    for k in range(40):
        sim.add_vehicle(["oA", "Az", "zx"], t=k * 0.5)
    sim.run(120)
    assert len(sim.edges["oA"].queue) > 5
    assert astar_route(sim, net, "o", "d") == ["oB", "Bd"]
    base = run_trip(sim, net, router, "ambulancia", "o", "d", "base")
    smart = run_trip(sim, net, router, "ambulancia", "o", "d", "ruteo")
    assert smart["t_real_s"] < base["t_real_s"]


def test_run_trip_contrato_y_no_altera_el_estado_vivo():
    sc = build_scenario(MOCK, horizon_s=3600, seed=4)
    sc.sim.run(300)
    n_before, t_before = len(sc.sim.vehicles), sc.sim.t
    r = run_trip(sc.sim, sc.net, sc.router, "bomberos", "n00", "n22", "base")
    keys = {"strategy", "vehicle_type", "t_free_s", "t_real_s", "delay_s", "stops", "waits",
            "slowest_edge", "route", "background"}
    assert keys <= r.keys()
    assert r["delay_s"] == pytest.approx(r["t_real_s"] - r["t_free_s"], abs=0.11) and r["delay_s"] >= -0.1
    assert r["slowest_edge"] in r["route"]
    assert {"trips_completed", "trips_pending", "total_delay_s"} <= r["background"].keys()
    assert len(sc.sim.vehicles) == n_before and sc.sim.t == t_before, "se mide sobre una copia"


def test_inyeccion_en_vivo_reproduce_la_prediccion():
    sc = build_scenario(MOCK, horizon_s=3600, seed=5)
    sc.sim.run(200)
    r = run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n00", "n22", "base", vid="amb_x")
    sc.sim.add_vehicle(r["route"], t=sc.sim.t, special="ambulancia", vid="amb_x")
    sc.sim.run(sc.sim.t + 1200)
    veh = sc.sim.vehicles["amb_x"]
    assert veh.t_end - veh.t_spawn == pytest.approx(r["t_real_s"], abs=0.11)


def test_errores():
    sc = build_scenario(MOCK, horizon_s=600, seed=1)
    with pytest.raises(TripError):
        run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n00", "n00")
    with pytest.raises(NotImplementedError):
        run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n00", "n22", "ola_verde")
