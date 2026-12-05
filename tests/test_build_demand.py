"""Demanda y Webster sobre la red mock."""
from pathlib import Path

from data.build_demand import LOST_S, build_od, build_signals, edge_volumes, webster
from sim.demand import Router
from sim.network import load_network, load_signals

MOCK = Path(__file__).resolve().parent.parent / "data" / "mock"


def test_webster_reparte_segun_flujo():
    cycle, (a, b) = webster([0.4, 0.2])
    assert a > b
    assert cycle == round(a + b + 2 * LOST_S, 1)


def test_demanda_y_semaforos(tmp_path):
    import json

    net = load_network(MOCK / "network.geojson")
    router = Router(net)
    od = build_od(net, router, total=1000, seed=1)
    assert abs(sum(od.values()) - 1000) < 5
    assert od == build_od(net, router, total=1000, seed=1)

    path = tmp_path / "signals.json"
    path.write_text(json.dumps(build_signals(net, edge_volumes(router, od))))
    signals = load_signals(path, net)
    assert set(signals) == net.signal_nodes
    for s in signals.values():
        assert abs(sum(g for g, _ in s.phases) - s.cycle_s) < 0.5
