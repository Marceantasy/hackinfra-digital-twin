"""La estrategia combinada usa la ruta de `ruteo` y la prioridad de `prioridad`."""
from sim.emergency import run_trip
from sim.scenario import build_scenario


def test_combina_ruta_y_prioridad():
    sc = build_scenario("data/mock", seed=3, horizon_s=1800)
    sc.sim.run(300)
    o, d = "n10", "n12"  # pasa por el semáforo n11
    smart = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "ruteo")
    both = run_trip(sc.sim, sc.net, sc.router, "ambulancia", o, d, "ruteo_prioridad")
    assert both["route"] == smart["route"]
    assert not smart["preempted_signals"]
    assert [p["node_id"] for p in both["preempted_signals"]] == ["n11"]
    assert both["t_real_s"] <= smart["t_real_s"]
