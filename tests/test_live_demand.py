"""Demanda en vivo: punta seguida de valle y reinicio automático del ciclo (la demo no se satura con las horas)."""
from pathlib import Path

import api.main as am
from sim.demand import load_profile

MOCK = Path(__file__).resolve().parent.parent / "data" / "mock"


def test_punta_seguida_de_valle():
    m = am.SimManager(MOCK)
    punta, _ = load_profile(MOCK / "demand_profile.json", "punta")
    valle, _ = load_profile(MOCK / "demand_profile.json", "valle")
    assert m._profile == punta + valle
    m.start(am.SimStart(period="valle"))
    assert m._profile == valle


def test_reinicio_automatico_conserva_parametros_y_controles():
    m = am.SimManager(MOCK)
    m.start(am.SimStart(demand_mult=0.8, period="punta", seed=7))
    m.speed = 100
    while m.sc.sim.t < am.LIVE_RESET_S:
        m.step(1.0)
    old = m.sc
    m.step(1.0)
    assert m.sc is not old, "se reinició al terminar el ciclo"
    assert m.sc.sim.t < 200
    assert m.params.demand_mult == 0.8 and m.params.seed == 7 and m.speed == 100 and m.running


def test_red_real_estable_varias_horas():
    data = Path(__file__).resolve().parent.parent / "data"
    if not (data / "network.geojson").exists():
        return
    m = am.SimManager(data)
    m.speed = 100
    worst = 0
    while m.sc.sim.t < am.LIVE_RESET_S - 1:
        m.step(1.0)
    for _ in range(3 * int(am.LIVE_RESET_S / 100)):  # 3 ciclos más (6 h simuladas)
        m.step(1.0)
        worst = max(worst, sum(1 for e in m.sc.sim.edges.values() if e.count >= e.storage))
    assert worst < 60, f"la red no se satura con las horas (máx. {worst} arcos llenos)"
