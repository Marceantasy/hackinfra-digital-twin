"""F1: isócronas de cobertura (`GET /coverage`)."""
import asyncio
from pathlib import Path

import api.main as am
from sim.coverage import compute_coverage, edge_costs

DATA = Path(__file__).resolve().parent.parent / "data"
ORIGIN = (-33.4545, -70.6045)


def _mgr(mult=0.5, warm=0.0):
    m = am.SimManager(DATA)
    if mult != 1.0 or warm:
        m.start(am.SimStart(demand_mult=mult))
    return m


def _cov(m):
    return asyncio.run(m.coverage(*ORIGIN))


def test_prioridad_nunca_es_mas_lenta_y_contrato():
    m = _mgr(1.5)
    m.step(60)
    r = _cov(m)
    assert r["origin_node"] and r["thresholds_s"] == [120.0, 180.0, 240.0] and r["edges"]
    assert all(e["t_prio_s"] <= e["t_base_s"] for e in r["edges"])
    s = r["summary"]
    for k in ("pct_len_2min", "pct_len_3min", "pct_len_4min"):
        assert s["prioridad"][k] >= s["base"][k]
    assert s["base"]["pct_len_4min"] >= s["base"]["pct_len_3min"] >= s["base"]["pct_len_2min"]


def test_red_vacia_ambos_costos_son_el_tiempo_libre():
    m = am.SimManager(DATA)
    sim = m.sc.sim
    for e in sim.edges.values():  # sin tráfico ni semáforos que esperar
        e.queue.clear()
    base, prio = edge_costs(sim)
    for eid, e in sim.edges.items():
        assert prio[eid] == e.free_time_s
        assert base[eid] >= e.free_time_s  # base suma la espera media en rojo, que no es tráfico


def test_los_tiempos_crecen_a_lo_largo_del_camino():
    edges = [("a", "1", "2", 100.0), ("b", "2", "3", 100.0), ("c", "3", "4", 100.0)]
    c = {"a": 10.0, "b": 20.0, "c": 30.0}
    r = compute_coverage(edges, c, c, "1")
    t = {e["edge_id"]: e["t_base_s"] for e in r["edges"]}
    assert t == {"a": 10.0, "b": 30.0, "c": 60.0}


def test_arcos_inalcanzables_no_se_incluyen_y_el_porcentaje_usa_la_red_total():
    edges = [("a", "1", "2", 100.0), ("x", "8", "9", 100.0)]
    c = {"a": 10.0, "x": 10.0}
    r = compute_coverage(edges, c, c, "1", thresholds_s=(240.0, 480.0))
    assert [e["edge_id"] for e in r["edges"]] == ["a"]
    assert r["summary"]["base"]["pct_len_4min"] == 50.0


def test_coverage_no_rompe_el_bucle_en_vivo():
    m = _mgr(1.0)
    m.speed = 20

    async def run():
        for _ in range(8):
            m.step(0.25)
            m.frame()
            await asyncio.gather(m.coverage(*ORIGIN), m.coverage(-33.4545, -70.597))

    asyncio.run(run())


def test_endpoint_http():
    from fastapi.testclient import TestClient
    with TestClient(am.app) as c:
        r = c.get("/coverage", params={"lat": ORIGIN[0], "lon": ORIGIN[1], "vehicle_type": "bomberos"})
        assert r.status_code == 200 and r.json()["summary"]["base"]
        assert c.get("/coverage", params={"lat": "x", "lon": 1}).status_code == 422
        r = c.get("/coverage", params={"lat": ORIGIN[0], "lon": ORIGIN[1], "thresholds": "120,180"}).json()
        assert r["thresholds_s"] == [120.0, 180.0] and set(r["summary"]["base"]) == {"pct_len_2min", "pct_len_3min"}
        assert c.get("/coverage", params={"lat": 1, "lon": 1, "thresholds": "5"}).status_code == 422
        assert c.get("/coverage", params={"lat": 1, "lon": 1, "thresholds": "a"}).status_code == 422
