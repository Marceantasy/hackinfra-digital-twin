"""E3: `anticipada_ruteo` y `agente_ruteo` en el motor (run_trip) y en la API (copia medida = simulación en vivo)."""
import os

os.environ["DATA_DIR"] = os.path.join(os.path.dirname(__file__), "..", "data", "mock")
os.environ["SIM_TICK_S"] = "0.05"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import api.main as api_main  # noqa: E402
from sim import agent  # noqa: E402
from sim.agent import Controller, follow_recommendation  # noqa: E402
from sim.emergency import advance, run_trip  # noqa: E402
from sim.metrics import corridor_of, measure_strategy  # noqa: E402
from sim.scenario import ROOT, build_scenario  # noqa: E402
from sim.sweep import default_trips  # noqa: E402


def _case():
    sc = build_scenario(ROOT / "data", horizon_s=3600)
    sc.sim.run(300)
    for _, o, d in default_trips(sc.net, sc.router):
        route = sc.router.route(o, d)
        if any(sc.net.edges[e].v in sc.sim.signals for e in route[1:-1]):
            return sc, o, d, route
    raise AssertionError("sin trayecto con semáforos")


def test_anticipada_ruteo_en_run_trip_coincide_con_el_banco_de_pruebas():
    sc, o, d, route = _case()
    ref = measure_strategy(sc.sim, sc.net, sc.router, corridor_of(sc.net, route), o, d, "ruteo_prioridad",
                           vid="e1", controller=Controller(follow_recommendation))
    base = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "ruteo_prioridad", vid="e1")
    got = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "anticipada_ruteo", vid="e1")
    assert got["delay_s"] == ref["delay_s"]
    assert got["delay_s"] <= base["delay_s"] + 1e-6, "no empeora a ruteo_prioridad"
    assert got["controller"]["kind"] == "regla"


def test_agente_sin_key_o_con_error_cae_a_la_regla(monkeypatch):
    def sin_key(self, *a, **k):
        raise RuntimeError("Falta VELUM_API_KEY")

    monkeypatch.setattr(agent.VelumPolicy, "__init__", sin_key)
    sc, o, d, _ = _case()
    regla = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "anticipada_ruteo", vid="e1")
    got = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "agente_ruteo", vid="e1")
    assert got["delay_s"] == regla["delay_s"]
    assert "regla" in got["controller"]["fallback"]


def test_api_inyecta_con_controlador_y_el_vivo_repite_lo_medido(monkeypatch):
    def sin_key(self, *a, **k):  # sin red: el agente usa la regla y no llama a la API
        raise RuntimeError("Falta VELUM_API_KEY")

    monkeypatch.setattr(agent.VelumPolicy, "__init__", sin_key)
    with TestClient(api_main.app) as client:
        client.post("/sim/start", json={"seed": 2})
        client.post("/sim/control", json={"action": "pause", "speed": 1})
        for strategy in ("anticipada_ruteo", "agente_ruteo"):
            r = client.post("/trip", json={"vehicle_type": "ambulancia", "origin": [-33.43, -70.62],
                                           "dest": [-33.4273, -70.6168], "strategy": strategy})
            assert r.status_code == 200, r.text
            res = r.json()
            assert res["strategy"] == strategy and res["injected"] and "controller" in res
            mgr = api_main.mgr
            assert res["vehicle_id"] in mgr.controllers
            sim = mgr.sc.sim
            while sim.vehicles[res["vehicle_id"]].t_end is None:  # sin pasarse: los terminados se purgan de la memoria
                advance(sim, sim.t + 30, mgr.controllers)
            m = sim.trip_metrics(res["vehicle_id"])
            assert m["t_real_s"] == pytest.approx(res["t_real_s"], abs=0.11), "lo medido = lo que se ve en vivo"


def test_agente_en_vivo_no_llama_a_la_red(monkeypatch):
    from sim.emergency import make_controller

    monkeypatch.setattr(agent.VelumPolicy, "__init__", lambda self, *a, **k: setattr(self, "cache_only", False)
                        or setattr(self, "cache_dir", ROOT / "outputs" / "no_existe") or setattr(self, "model", "m")
                        or setattr(self, "key", "k") or setattr(self, "log", None)
                        or [setattr(self, n, 0) for n in ("calls", "cached", "errors", "changed", "decisions")] and None)
    ctl, _ = make_controller("agente_ruteo", 0.0, live=True)
    assert ctl.policy.cache_only
    rec = {"n1"}
    got = ctl.policy([{"node": "n1", "edge": "e", "next": "x", "tipo": "ruta"}], rec)
    assert got == rec and ctl.policy.errors == 1, "sin caché sigue la regla, sin llamar a la red"


def test_trip_entrega_los_tiempos_reales_por_cuadra():
    sc, o, d, route = _case()
    r = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "base", vid="e1")
    times = r["edge_times"]
    assert [t[0] for t in times] == r["route"]
    assert all(a <= b for _, a, b in times) and all(times[i][2] <= times[i + 1][1] + 0.11 for i in range(len(times) - 1))
    assert times[-1][2] == pytest.approx(r["t_real_s"], abs=0.2)
