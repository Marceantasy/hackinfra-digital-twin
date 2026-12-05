from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_network_contract():
    net = client.get("/network").json()
    lines = [f for f in net["features"] if f["geometry"]["type"] == "LineString"]
    points = [f for f in net["features"] if f["geometry"]["type"] == "Point"]
    assert lines and points
    assert {"edge_id", "u", "v", "length_m", "lanes", "maxspeed_kmh", "storage_veh"} <= lines[0]["properties"].keys()
    assert {p["properties"]["control"] for p in points} <= {"signal", "stop", "give_way", "none"}


def test_trip_mock():
    r = client.post("/trip", json={"vehicle_type": "bomberos", "origin": [-33.43, -70.62],
                                   "dest": [-33.428, -70.617], "strategy": "prioridad"}).json()
    assert r["strategy"] == "prioridad" and r["vehicle_type"] == "bomberos"
    assert r["delay_s"] == r["t_real_s"] - r["t_free_s"]


def test_stream_mock():
    with client.websocket_connect("/sim/stream") as ws:
        frame = ws.receive_json()
    assert {"t", "edges", "vehicles", "signals"} <= frame.keys()
    assert any(v["special"] == "ambulancia" for v in frame["vehicles"])
