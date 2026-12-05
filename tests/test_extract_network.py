"""Reglas de extract_network que no requieren descargar nada de OSM."""
import networkx as nx

from data.extract_network import lanes_per_direction, maxspeed_kmh, snap_controls


def test_lanes():
    assert lanes_per_direction({"lanes": "4", "oneway": False}) == (2, True)
    assert lanes_per_direction({"lanes": ["3", "2"], "oneway": True}) == (2, True)
    assert lanes_per_direction({"lanes": "3", "lanes:backward": "1", "reversed": True}) == (1, True)
    assert lanes_per_direction({"highway": "primary_link"}) == (3, False)


def test_maxspeed():
    assert maxspeed_kmh({"maxspeed": "60"}) == (60.0, True)
    assert maxspeed_kmh({"highway": "residential", "maxspeed": "signals"}) == (40.0, False)


def test_snap_controls():
    # cruce en 0 con tres brazos; semáforo a 20 m del cruce y pare a mitad de una cuadra de 300 m
    G = nx.MultiDiGraph()
    G.add_node(1, highway="traffic_signals")
    G.add_node(5, highway="stop")
    for a, b, length in ((1, 0, 20), (0, 2, 100), (0, 3, 100), (3, 5, 150), (5, 4, 150)):
        G.add_edge(a, b, length=length)
    assert snap_controls(G) == ({0: "signal"}, 1)
