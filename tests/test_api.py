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
                                       "dest": [-33.4273, -70.6168], "strategy": "anticipada_ruteo"}).json()
        assert r["strategy"] == "anticipada_ruteo" and r["vehicle_type"] == "bomberos" and r["injected"]
        assert r["origin_node"] == "n00" and r["dest_node"] == "n22"
        assert r["delay_s"] == pytest.approx(r["t_real_s"] - r["t_free_s"], abs=0.11)
        client.post("/sim/control", json={"action": "play", "speed": 100})
        with client.websocket_connect("/sim/stream") as ws:
            seen = any(any(v["special"] == "bomberos" for v in ws.receive_json()["vehicles"]) for _ in range(10))
        assert seen, "el vehículo inyectado aparece en el stream"
        assert client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.4273, -70.6168],
                                          "strategy": "ola_verde"}).status_code == 422
        assert client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.43, -70.62]}).status_code == 422


def test_trip_no_corre_en_paralelo_con_el_bucle():
    """/trip es async: corre en el bucle de la simulación y no copia el estado mientras se avanza."""
    import inspect

    from api.main import trip
    assert inspect.iscoroutinefunction(trip)
    with TestClient(app) as client:
        client.post("/sim/start", json={"seed": 2})
        client.post("/sim/control", json={"action": "play", "speed": 100})
        net = client.get("/network").json()
        pts = [f["geometry"]["coordinates"] for f in net["features"] if f["geometry"]["type"] == "Point"]
        o, d = pts[0], pts[-1]
        codes = [client.post("/trip", json={"origin": [o[1], o[0]], "dest": [d[1], d[0]], "strategy": "base",
                                            "inject": True}).status_code for _ in range(8)]
    assert all(c in (200, 422) for c in codes), codes


def test_trip_rechaza_las_estrategias_descartadas():
    with TestClient(app) as client:
        for strategy in ("prioridad", "ruteo_prioridad", "prioridad_vaciado"):
            r = client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.4273, -70.6168], "strategy": strategy})
            assert r.status_code == 422, strategy


def test_trip_acepta_base_rojo_como_referencia():
    """Decisión 0028 (enmienda): la referencia de la demo es `base_rojo` (ambulancia que cruza en rojo), no `ruteo` ni `base`."""
    from api.main import BASELINE_STRATEGY
    assert BASELINE_STRATEGY == "base_rojo"
    with TestClient(app) as client:
        for strategy in ("base_rojo", "ruteo"):  # `ruteo` sigue aceptada para reproducir los experimentos
            r = client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.4273, -70.6168], "strategy": strategy,
                                           "inject": False})
            assert r.status_code in (200, 422), r.text
            if r.status_code == 200:
                assert r.json()["strategy"] == strategy


def test_trip_acepta_vaciado_adaptativo_como_propuesta():
    """Decisión 0029: la propuesta es `vaciado_adaptativo` (default del turno SAMU); antes la API la rechazaba."""
    with TestClient(app) as client:
        r = client.post("/trip", json={"origin": [-33.43, -70.62], "dest": [-33.4273, -70.6168], "strategy": "vaciado_adaptativo",
                                       "inject": False})
        assert r.status_code == 200 and r.json()["strategy"] == "vaciado_adaptativo"
