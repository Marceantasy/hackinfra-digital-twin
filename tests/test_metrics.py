"""Tests de las métricas de comparación y del resumen del barrido (Fase 4)."""
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT, build_scenario
from sim.sweep import summarize

MOCK = ROOT / "data" / "mock"


def _sc():
    sc = build_scenario(MOCK, demand_mult=1.5, horizon_s=3600, seed=42)
    sc.sim.run(600)
    return sc


def test_corridor_transversales():
    sc = _sc()
    route = sc.router.route("n10", "n12")  # avenida central: n10 → n11 → n12
    c = corridor_of(sc.net, route)
    assert set(c.route) == set(route)
    # en n11 llegan 4 accesos: el de la ruta, el contrasentido (n12→n11) y 2 transversales (n01, n21)
    ups = sorted(sc.net.edges[e].u for e in c.cross)
    assert ups == ["n01", "n21"]


def test_measure_strategy_contrato_y_copia():
    sc = _sc()
    route = sc.router.route("n10", "n12")
    c = corridor_of(sc.net, route)
    n_before, t_before = len(sc.sim.vehicles), sc.sim.t
    rows = {st: measure_strategy(sc.sim, sc.net, sc.router, c, "n10", "n12", st) for st in ("base", "prioridad", "ruteo")}
    assert len(sc.sim.vehicles) == n_before and sc.sim.t == t_before, "se mide sobre una copia"
    for r in rows.values():
        assert r["arrived"] and r["delay_s"] >= -0.1
        assert {"bg_total_delay_s", "cross_queue_mean", "cross_queue_max", "gridlock_releases"} <= r.keys()
    assert rows["prioridad"]["delay_s"] <= rows["base"]["delay_s"]


def test_summarize_pareado_y_no_llegadas():
    def row(st, seed, delay, arrived=True, bg=100.0, xq=2.0):
        return {"demand_mult": 1.0, "seed": seed, "trip": "t", "strategy": st, "delay_s": delay if arrived else None,
                "arrived": arrived, "bg_total_delay_s": bg, "bg_trips_pending": 5, "cross_queue_mean": xq,
                "cross_queue_max": 4, "gridlock_releases": 0}
    rows = [row("base", 1, 100), row("prioridad", 1, 20, xq=3.0),
            row("base", 2, 0, arrived=False), row("prioridad", 2, 50)]
    summary, meta = summarize(rows)
    prio = next(s for s in summary if s["strategy"] == "prioridad")
    base = next(s for s in summary if s["strategy"] == "base")
    assert base["not_arrived"] == 1 and meta["not_arrived"] == 1
    assert prio["delay_vs_base_s"] == -80.0, "solo el par donde llegaron ambas"
    assert prio["cross_queue_vs_base_pct"] == 25.0


def test_trayectos_siguen_la_avenida_y_no_se_repiten():
    from sim.sweep import corridor_endpoints, default_trips
    sc = _sc()
    ends = {sense: (o, d) for sense, o, d in corridor_endpoints(sc.net, "Central")}
    assert ends == {"O→P": ("n10", "n12"), "P→O": ("n12", "n10")}
    trips = default_trips(sc.net, sc.router, n_random=0, name_key="Central", label="Central")
    assert [t[0] for t in trips] == ["Central O→P", "Central P→O"]
    pairs = [(o, d) for _, o, d in trips]
    assert len(pairs) == len(set(pairs))
