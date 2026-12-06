"""F2: turno de llamadas SAMU (docs/handoff-funcionalidades.md, decisión 0025)."""
import asyncio
import os
import time
from pathlib import Path

import api.main as am

DATA = Path(__file__).resolve().parent.parent / "data"


def _llamadas(seed, pasos=400):
    m = am.SimManager(DATA)
    m.speed = 20
    m.shift.start(am.CallsStart(rate_per_h=30, seed=seed), m.sc.sim.t)
    out = []
    for _ in range(pasos):
        m.step(0.25)
        out += m.pop_calls()
    return m, out


def test_mismas_llamadas_con_la_misma_semilla_y_desde_bases_reales():
    _, a = _llamadas(7)
    _, b = _llamadas(7)
    assert a and [(c["t_call"], c["origin_label"], c["dest_node"]) for c in a] == \
           [(c["t_call"], c["origin_label"], c["dest_node"]) for c in b]
    assert {c["origin_label"] for c in a} <= {x[0] for x in am.SHIFT_BASES}
    _, c = _llamadas(8)
    assert [x["t_call"] for x in c] != [x["t_call"] for x in a]


def test_despacho_de_llamadas_y_estadisticas_coherentes():
    m, calls = _llamadas(3)
    for call in calls[:4]:
        asyncio.run(m.run_call(call))
    for _ in range(400):  # que lleguen
        m.step(0.25)
    st = m.calls_stats()
    assert st["n_called"] >= len(calls) and st["n_measured"] + st["failed"] == 4  # el turno sigue generando llamadas
    assert 0 < st["n_arrived"] <= st["n_measured"]
    for k in ("chosen", "base"):
        assert 0 <= st[k]["pct_under"] <= 100 and st[k]["p90_travel_s"] > 0
    assert st["chosen"]["mean_delay_s"] <= st["base"]["mean_delay_s"] + 1e-6  # anticipada_ruteo no empeora en promedio
    assert len(st["recent"]) <= 8 and all("vehicle_id" in r for r in st["recent"])


def test_detener_descarta_llamadas_en_curso_y_el_reinicio_de_ciclo_no_corta_el_turno():
    m, calls = _llamadas(5)
    m.stop_shift()
    asyncio.run(m.run_call(calls[0]))  # de un turno anterior: se descarta
    st = m.calls_stats()
    assert not st["running"] and st["n_measured"] == 0
    # el reinicio del ciclo (SimManager.start desde _step) NO detiene el turno
    m.shift.start(am.CallsStart(rate_per_h=30, seed=1), m.sc.sim.t)
    m.start(m.params)
    assert m.shift.running
    got = []
    for _ in range(400):
        m.step(0.25)
        got += m.pop_calls()
    assert got, "después de reiniciar la simulación siguen apareciendo llamadas"


def test_api_turno_con_estres(monkeypatch):
    os.environ["DATA_DIR"] = str(DATA)
    from fastapi.testclient import TestClient
    with TestClient(am.app) as client:
        client.post("/sim/control", json={"action": "play", "speed": 100})
        r = client.post("/calls/start", json={"rate_per_h": 30, "strategy": "anticipada_ruteo", "seed": 2})
        assert r.status_code == 200 and r.json()["running"] and r.json()["shift_id"]
        assert client.post("/calls/start", json={"rate_per_h": 99}).status_code == 422
        t0 = client.get("/sim/state").json()["summary"]["t"]
        for _ in range(3):  # despachos manuales mezclados con las llamadas del turno
            client.post("/trip", json={"origin": [-33.4545, -70.612], "dest": [-33.4545, -70.597], "strategy": "anticipada_ruteo"})
            time.sleep(1.0)
        st = client.get("/calls/stats").json()
        for _ in range(30):  # a 30 llamadas/h la primera puede tardar unos minutos simulados
            if st["n_measured"] >= 1:
                break
            time.sleep(0.5)
            st = client.get("/calls/stats").json()
        assert st["n_called"] >= 1 and st["n_measured"] >= 1, st
        assert client.get("/sim/state").json()["summary"]["t"] > t0, "el reloj sigue vivo"
        client.post("/sim/start", json={"demand_mult": 1.0})  # el slider detiene y limpia el turno
        st = client.get("/calls/stats").json()
        assert not st["running"] and st["n_called"] == 0


def test_reinicio_del_ciclo_no_rompe_las_estadisticas():
    """Critic #48: tras el reinicio automático (sim.t vuelve a 1800) las llamadas medidas siguen contando como
    llegadas y las nuevas quedan primero en `recent`."""
    m, calls = _llamadas(3)
    for call in calls[:3]:
        asyncio.run(m.run_call(call))
    for _ in range(400):
        m.step(0.25)
    before = m.calls_stats()
    assert before["n_arrived"] == 3
    m.pop_calls()
    m.cycle_s = m.sc.sim.t  # fuerza el reinicio del ciclo en el próximo paso
    m.step(0.25)
    m.cycle_s = 10**9
    assert m.sc.sim.t < before["recent"][0]["t_call"], "la simulación se reinició"
    after = m.calls_stats()
    assert after["n_arrived"] == 3 and after["chosen"] == before["chosen"]
    assert all(r["arrived"] for r in after["recent"])
    new = []
    for _ in range(600):
        m.step(0.25)
        new += m.pop_calls()
    assert new and new[0]["t_call"] > max(r["t_call"] for r in before["recent"]), "el tiempo del turno no retrocede"
    asyncio.run(m.run_call(new[0]))
    assert m.calls_stats()["recent"][0]["t_call"] == new[0]["t_call"]


def test_llamadas_en_cola_de_antes_del_reinicio_se_descartan():
    m, _ = _llamadas(4)
    for _ in range(300):  # se acumulan sin despachar
        m.step(0.25)
    assert m._pending_calls
    m.cycle_s = m.sc.sim.t
    m.step(0.25)
    assert all(c["epoch"] == m.shift.epoch for c in m.pop_calls())
