"""Tests del spike del motor: 2 arcos + 1 semáforo, spillback, pare, conservación y copia de estado."""
import time

import pytest

from sim.engine import Edge, Signal, Simulation

MOV = ("a", "b")


def two_edges(storage_b: int = 0, lanes: int = 1) -> list[Edge]:
    # a: 140 m a 50 km/h (~10 s libres); b: 140 m
    return [Edge("a", "n0", "n1", 140, lanes, 50), Edge("b", "n1", "n2", 140, lanes, 50, storage=storage_b)]


def signal(green_s: float, red_s: float, offset: float = 0.0) -> Signal:
    # fase 0 = verde para a->b; fase 1 = otra fase (rojo para a->b)
    return Signal("n1", green_s + red_s, [(green_s, {MOV}), (red_s, set())], offset)


def test_rojo_bloquea_y_verde_descarga():
    # rojo en t ∈ [0, 60), verde en [60, 90)
    sim = Simulation(two_edges(), {"n1": Signal("n1", 90, [(60, set()), (30, {MOV})])})
    vid = sim.add_vehicle(["a", "b"], t=0)
    sim.run(59)
    assert sim.vehicles[vid].idx == 0, "no debe cruzar en rojo"
    sim.run(200)
    m = sim.trip_metrics(vid)
    assert m["t_real_s"] == pytest.approx(60 + sim.edges["b"].free_time_s, abs=0.1)
    assert m["stops"] == 1 and m["waits"][0]["node_id"] == "n1"


def test_tasa_de_descarga_saturacion():
    for lanes in (1, 2):
        sim = Simulation(two_edges(lanes=lanes), {"n1": signal(30, 30)})
        for k in range(30):
            sim.add_vehicle(["a", "b"], t=0)  # todos llegan juntos a la cola (t=10 s)
        sim.run(10 + 20 - 1e-6)  # 20 s de verde desde que llegan
        crossed = sum(1 for v in sim.vehicles.values() if v.idx == 1)
        assert crossed == pytest.approx(20 / (2.0 / lanes), abs=1), "≈ 1 veh / 2 s por pista"


def test_spillback_bloquea_aunque_haya_verde():
    # b solo almacena 3 vehículos y su salida (c) está bloqueada por un rojo permanente en n2
    edges = two_edges(storage_b=3) + [Edge("c", "n2", "n3", 140, 1, 50)]
    # n2: rojo para b->c durante 999 s, luego verde
    sim = Simulation(edges, {"n2": Signal("n2", 2000, [(999, set()), (1001, {("b", "c")})])})
    sim.gridlock_release_s = None  # aquí se prueba el spillback puro, sin la regla anti-bloqueo
    for _ in range(6):
        sim.add_vehicle(["a", "b", "c"], t=0)
    sim.run(300)  # n1 sin semáforo (siempre "verde"), pero b se llena
    assert sim.edges["b"].count == 3
    assert len(sim.edges["a"].queue) == 3, "los otros 3 esperan en a por spillback"
    sim.run(1100)  # se abre n2: todo debe fluir y completarse
    assert len(sim.completed) == 6


def test_pare_detencion_minima():
    sim = Simulation(two_edges(), stops={"n1"})
    vid = sim.add_vehicle(["a", "b"], t=0)
    sim.run(100)
    m = sim.trip_metrics(vid)
    assert m["delay_s"] == pytest.approx(2.0, abs=0.01) and m["stops"] == 1


def test_conservacion_de_vehiculos():
    sim = Simulation(two_edges(storage_b=5), {"n1": signal(20, 40)}, seed=1)
    for k in range(50):
        sim.add_vehicle(["a", "b"], t=k * 1.5)
    for t in range(0, 400, 7):
        sim.run(t)
        on_net = sum(e.count for e in sim.edges.values())
        not_yet = sum(1 for v in sim.vehicles.values() if v.t_enter is None)
        assert len(sim.completed) + on_net + not_yet == 50
    assert sim.pending() == [] or sim.t < 400


def _scenario() -> Simulation:
    sim = Simulation(two_edges(), {"n1": signal(30, 30)}, seed=7)
    for k in range(40):
        sim.add_vehicle(["a", "b"], t=sim.rng.uniform(0, 120))
    return sim


def test_copia_de_estado_determinista_e_independiente():
    sim = _scenario()
    sim.run(50)  # estado "a mitad de camino"
    base, alt = sim.copy(), sim.copy()

    base.run(400)
    sim.run(400)
    assert [(v, sim.vehicles[v].t_end) for v in sim.completed] == \
           [(v, base.vehicles[v].t_end) for v in base.completed], "misma copia ⇒ mismo resultado"

    # estrategia distinta sobre la copia: semáforo siempre en verde
    alt.signals["n1"] = Signal("n1", 60, [(60, {MOV})])
    alt.run(400)
    t_base = sum(base.vehicles[v].t_end - base.vehicles[v].t_spawn for v in base.completed)
    t_alt = sum(alt.vehicles[v].t_end - alt.vehicles[v].t_spawn for v in alt.completed)
    assert t_alt < t_base
    assert sim.signals["n1"].cycle_s == 60 and len(sim.signals["n1"].phases) == 2, "el original no cambia"


def test_costo_de_copia_razonable():
    # ~200 arcos y 3000 vehículos (orden de magnitud de un área de ~1 km)
    edges = [Edge(f"e{i}", f"n{i}", f"n{i+1}", 100, 2, 50) for i in range(200)]
    sim = Simulation(edges)
    for k in range(3000):
        i = k % 190
        sim.add_vehicle([f"e{i}", f"e{i+1}", f"e{i+2}"], t=k * 0.1)
    sim.run(150)
    t0 = time.perf_counter()
    sim.copy()
    assert time.perf_counter() - t0 < 1.0
