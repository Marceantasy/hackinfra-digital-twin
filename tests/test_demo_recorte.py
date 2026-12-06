"""Tests del recorte de la demo (data/demo, generado por data/build_demo.py)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "data" / "demo"
sys.path.insert(0, str(ROOT / "data"))

from build_demo import BBOX, CLUSTER_M, cluster_crossings, dist_m  # noqa: E402
from sim.network import load_network, load_signals  # noqa: E402
from sim.scenario import build_scenario  # noqa: E402


@pytest.fixture(scope="module")
def demo():
    geo = json.loads((DEMO / "network.geojson").read_text(encoding="utf-8"))
    edges = [f for f in geo["features"] if f["geometry"]["type"] == "LineString"]
    xy = {f["properties"]["node_id"]: tuple(f["geometry"]["coordinates"])
          for f in geo["features"] if f["geometry"]["type"] == "Point"}
    clusters = cluster_crossings(edges, xy, CLUSTER_M)
    net = load_network(DEMO / "network.geojson")
    signals = json.loads((DEMO / "signals.json").read_text(encoding="utf-8"))
    return geo, edges, xy, clusters, net, signals


def test_recorte_dentro_del_rectangulo(demo):
    _, edges, xy, *_ = demo
    assert edges and all(BBOX[0] <= x <= BBOX[2] and BBOX[1] <= y <= BBOX[3] for x, y in xy.values())


def test_todo_cruce_tiene_semaforo_y_solo_los_cruces(demo):
    _, _, _, clusters, net, _ = demo
    crossing_nodes = {n for c in clusters for n in c}
    assert net.signal_nodes == crossing_nodes
    assert not net.stops and not net.give_ways


def test_no_hay_dos_cruces_con_semaforo_cerca(demo):
    _, _, xy, clusters, _, _ = demo
    for i, a in enumerate(clusters):
        for b in clusters[i + 1:]:
            assert min(dist_m(xy[p], xy[q]) for p in a for q in b) >= CLUSTER_M


def test_un_controlador_por_cruce(demo):
    """Todos los nodos de un cruce comparten ciclo y reparto de verdes (cambian de fase a la vez)."""
    _, _, _, clusters, _, signals = demo
    for c in clusters:
        progs = {(s["cycle_s"], s["offset_s"], tuple(p["green_s"] for p in s["phases"]))
                 for n in c if (s := signals.get(n))}
        assert len(progs) <= 1, c


def test_arcos_internos_despejan_en_todas_las_fases(demo):
    _, _, _, clusters, net, signals = demo
    for c in clusters:
        group = set(c)
        for n in c:
            for e in net.in_edges.get(n, []):
                if net.edges[e].u in group and n in signals:
                    for ph in signals[n]["phases"]:
                        assert any(m[0] == e for m in ph["movements"]), (n, e)


def test_motor_fluye_sin_bloqueo_en_el_recorte():
    sc = build_scenario(DEMO, 1.0, "punta", 42, horizon_s=1800)
    signals = load_signals(DEMO / "signals.json", sc.net)
    assert set(signals) == sc.net.signal_nodes
    sc.sim.run(1800)
    done = sum(1 for v in sc.sim.vehicles.values() if v.t_end is not None)
    assert done / len(sc.sim.vehicles) > 0.8  # con 100 % de demanda la red no se bloquea


def test_frames_de_respaldo_siguen_el_contrato():
    lines = (DEMO / "frames.jsonl").read_text(encoding="utf-8").splitlines()
    frames = [json.loads(line) for line in lines[:3]]
    edge_ids = {f["properties"]["edge_id"] for f in json.loads((DEMO / "network.geojson").read_text(
        encoding="utf-8"))["features"] if f["geometry"]["type"] == "LineString"}
    assert len(lines) > 30
    for f in frames:
        assert {"t", "edges", "vehicles", "signals"} <= f.keys()
        assert {e["edge_id"] for e in f["edges"]} == edge_ids
