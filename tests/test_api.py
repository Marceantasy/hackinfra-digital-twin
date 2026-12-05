"""Tests de la API conectada al motor (con los datos de data/mock/)."""
import os

os.environ["DATA_DIR"] = os.path.join(os.path.dirname(__file__), "..", "data", "mock")
os.environ["SIM_TICK_S"] = "0.05"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402


def test_network_contract():
    with TestClient(app) as client:
        net = client.get("/network").json()
    lines = [f for f in net["features"] if f["geometry"]["type"] == "LineString"]
    points = [f for f in net["features"] if f["geometry"]["type"] == "Point"]
    assert lines and points
    assert {"edge_id", "u", "v", "length_m", "lanes", "maxspeed_kmh", "storage_veh"} <= lines[0]["properties"].keys()
    assert {p["properties"]["control"] for p in points} <= {"signal", "stop", "give_way", "none"}


def test_start_control_y_estado():
    with TestClient(app) as client:
        r = client.post("/sim/start", json={"demand_mult": 1.5, "period": "valle", "seed": 3}).json()
        assert r["params"] == {"demand_mult": 1.5, "period": "valle", "seed": 3} and r["running"]
        r = client.post("/sim/control", json={"action": "pause", "speed": 20}).json()
        assert not r["running"] and r["speed"] == 20
        t0 = client.get("/sim/state").json()["summary"]["t"]
        assert client.get("/sim/state").json()["summary"]["t"] == t0, "en pausa no avanza"
        assert client.post("/sim/start", json={"demand_mult": 9}).status_code == 422


def test_stream_entrega_frames_del_motor():
    with TestClient(app) as client:
        client.post("/sim/start", json={"seed": 1})
        client.post("/sim/control", json={"action": "play", "speed": 100})
        with client.websocket_connect("/sim/stream") as ws:
            frames = [ws.receive_json() for _ in range(6)]
    assert all({"t", "edges", "vehicles", "signals"} <= f.keys() for f in frames)
    assert frames[-1]["t"] > frames[0]["t"], "el tiempo simulado avanza"
    assert len(frames[-1]["edges"]) == 24
    assert any(f["vehicles"] for f in frames), "hay tráfico de fondo"


def test_trip_real_e_inyeccion_en_vivo():
    with TestClient(app) as client:
        client.post("/sim/start", json={"seed": 2})
        client.post("/sim/control", json={"action": "pause", "speed": 1})
        r = client.post("/trip", json={"vehicle_type": "bomberos", "origin": [-33.43, -70.62],
                                       "dest": [-33.4273, -70.6168], "strategy": "ruteo"}).json()
        assert r["strategy"] == "ruteo" and r["vehicle_type"] == "bomberos" and r["injected"]
        assert r["origin_node"] == "n00" and r["dest_node"] == "n22"
        assert r["delay_s"] == pytest.approx(r["t_real_s"] - r["t_free_s"], abs=0.11)
        client.post("/sim/control", json={"action": "play", "speed": 100})
        with client.websocket_connect("/sim/stream") as ws:
            seen = any(any(v["special"] == "bomberos" for v in ws.receive_json()["vehicles"]) for _ in range(10))
        assert seen, "el vehículo inyectado aparece en el stream"
        assert client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.4273, -70.6168],
                                          "strategy": "ola_verde"}).status_code == 501
        assert client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.43, -70.62]}).status_code == 422
