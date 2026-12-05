"""Tests de la Fase 2: grafo desde geojson, ceda el paso, demanda OD, frames y escenario completo."""
import json

import pytest

from sim.demand import Router
from sim.engine import Edge, Signal, Simulation
from sim.frames import build_frame
from sim.network import default_signal, load_network, load_signals
from sim.scenario import ROOT, build_scenario, summary

MOCK = ROOT / "data" / "mock"


def test_red_desde_geojson():
    net = load_network(MOCK / "network.geojson")
    assert len(net.edges) == 24 and len(net.node_xy) == 9
    e = next(iter(net.edges.values()))
    assert e.storage == int(e.length_m * e.lanes // 7)
    assert net.signal_nodes == {"n11"} and net.stops == {"n01", "n21"}
    # en los pares la calle secundaria (1 pista) cede; la avenida (2 pistas) no
    for eid in net.in_edges["n01"]:
        assert (eid in net.minor_edges) == (net.edges[eid].lanes == 1)


def test_semaforo_por_defecto_agrupa_por_eje():
    net = load_network(MOCK / "network.geojson")
    sig = default_signal(net, "n11")
    greens = [m for _, m in sig.phases if m]
    assert len(greens) == 2
    ins = [{a for a, _ in m} for m in greens]
    assert ins[0].isdisjoint(ins[1]) and len(ins[0] | ins[1]) == 4


def test_signals_json_incompleto_no_bloquea_giros():
    # un movimiento no listado hereda el verde de su arco de entrada
    sig = Signal("n", 60, [(30, {("a", "b")}), (30, {("x", "y")})])
    assert sig.allows(("a", "z"), 10) and not sig.allows(("a", "z"), 40)
    assert sig.next_green(("a", "z"), 40) == pytest.approx(60)


def test_ceda_el_paso_espera_fila_de_la_prioritaria():
    edges = [Edge("maj", "n0", "x", 140, 2, 50), Edge("min", "m0", "x", 140, 1, 50),
             Edge("out", "x", "n2", 140, 2, 50), Edge("blk", "n2", "n3", 140, 2, 50)]
    # 'out'->'blk' bloqueado por rojo: la cola en 'maj' persiste; 'min' debe ceder
    sim = Simulation(edges, {"n2": Signal("n2", 1000, [(500, set()), (500, {("out", "blk")})])},
                     give_ways={"x"}, minor_edges={"min"})
    for _ in range(int(edges[2].storage) + 3):
        sim.add_vehicle(["maj", "out", "blk"], t=0)
    vid = sim.add_vehicle(["min", "out", "blk"], t=0)
    sim.run(400)
    assert sim.vehicles[vid].idx == 0, "con fila en la prioritaria, la secundaria no cruza"
    sim.run(2000)
    assert sim.vehicles[vid].t_end is not None


def test_router_y_demanda():
    sc = build_scenario(MOCK, horizon_s=600, seed=1)
    assert sc.info["scheduled"] > 0 and sc.info["unroutable_pairs"] == 0
    r = sc.router.route("n00", "n22")
    assert r and sc.net.edges[r[0]].u == "n00" and sc.net.edges[r[-1]].v == "n22"
    more = build_scenario(MOCK, demand_mult=1.5, horizon_s=600, seed=1)
    assert more.info["scheduled"] > sc.info["scheduled"]


def test_escenario_conserva_vehiculos_y_completa_viajes():
    sc = build_scenario(MOCK, horizon_s=900, seed=3)
    sim = sc.sim
    for t in range(60, 1201, 60):
        sim.run(t)
        on_net = sum(e.count for e in sim.edges.values())
        waiting = sum(1 for v in sim.vehicles.values() if v.t_enter is None and v.t_spawn <= sim.t)
        started = sum(1 for v in sim.vehicles.values() if v.t_spawn <= sim.t)
        assert len(sim.completed) + on_net + waiting == started
    s = summary(sim)
    assert s["trips_completed"] > 0.9 * s["trips_started"]


def test_frame_cumple_contrato():
    sc = build_scenario(MOCK, horizon_s=600, seed=2)
    sc.sim.run(300)
    fr = build_frame(sc.sim, sc.net)
    json.dumps(fr)
    assert {"t", "edges", "vehicles", "signals"} <= fr.keys()
    assert len(fr["edges"]) == 24 and all(0 <= e["occupancy"] <= 1 for e in fr["edges"])
    lons = [x for x, _ in sc.net.node_xy.values()]
    lats = [y for _, y in sc.net.node_xy.values()]
    for v in fr["vehicles"]:
        assert min(lons) - 1e-6 <= v["lon"] <= max(lons) + 1e-6
        assert min(lats) - 1e-6 <= v["lat"] <= max(lats) + 1e-6
        assert v["special"] is None


def test_escenario_determinista_con_semilla():
    a = build_scenario(MOCK, horizon_s=600, seed=9)
    b = build_scenario(MOCK, horizon_s=600, seed=9)
    a.sim.run(900)
    b.sim.run(900)
    assert summary(a.sim) == summary(b.sim)
