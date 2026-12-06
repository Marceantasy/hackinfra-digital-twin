"""Bloqueo circular por spillback y regla anti-bloqueo (GRIDLOCK_RELEASE_S)."""
from pathlib import Path

import pytest

from sim.engine import GRIDLOCK_RELEASE_S, Edge, Signal, Simulation

DATA = Path(__file__).resolve().parent.parent / "data"


def _ring() -> Simulation:
    """Anillo n0→n1→n2→n3→n0 con arcos de 3 autos de capacidad y una salida en cada nodo.
    Cada arco del anillo se llena con autos que quieren seguir al siguiente arco (también lleno):
    nadie puede avanzar sin la regla anti-bloqueo."""
    edges = [Edge(f"r{i}", f"n{i}", f"n{(i + 1) % 4}", 21, 1, 50) for i in range(4)]
    edges += [Edge(f"x{i}", f"n{i}", f"o{i}", 140, 1, 50) for i in range(4)]
    sim = Simulation(edges)
    for i in range(4):
        for _ in range(3):
            sim.add_vehicle([f"r{i}", f"r{(i + 1) % 4}", f"x{(i + 2) % 4}"], t=0)
    return sim


def test_anillo_sin_regla_queda_bloqueado():
    sim = _ring()
    sim.gridlock_release_s = None
    sim.run(5000)
    assert len(sim.completed) == 0 and all(sim.edges[f"r{i}"].count == 3 for i in range(4))


def test_anillo_con_regla_se_desbloquea():
    sim = _ring()
    sim.run(GRIDLOCK_RELEASE_S - 1)
    assert len(sim.completed) == 0, "antes del plazo sigue bloqueado"
    sim.run(2000)
    assert len(sim.completed) == 12
    assert sim.gridlock_releases, "se registran las entradas forzadas"
    assert all(e.count == 0 for e in sim.edges.values())


def test_regla_no_actua_en_spillback_corto():
    # una fila que se libera antes del plazo no debe forzar nada
    edges = [Edge("a", "n0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 14, 1, 50), Edge("c", "n2", "n3", 140, 1, 50)]
    sim = Simulation(edges)
    for k in range(10):
        sim.add_vehicle(["a", "b", "c"], t=k)
    sim.run(1000)
    assert len(sim.completed) == 10 and sim.gridlock_releases == []


def test_plazo_se_reinicia_si_hubo_espacio_durante_un_rojo():
    """Caso del critic (PR #11): v1 sin espacio de t≈10 a t=70; en t=70 se libera c pero n2 está en rojo
    hasta t=200 y c se vuelve a llenar. El plazo debe contar desde t=200 (entrada forzada en t≈320), no desde t≈10."""
    edges = [Edge("b", "n1", "n2", 140, 1, 50), Edge("e", "m1", "n2", 140, 1, 50),
             Edge("c", "n2", "n3", 7, 1, 50), Edge("d", "n3", "n4", 140, 1, 50)]
    sigs = {"n2": Signal("n2", 1000, [(70, {("b", "c")}), (130, {("e", "c")}), (800, {("b", "c")})]),
            "n3": Signal("n3", 1000, [(70, set()), (2, {("c", "d")}), (928, set())])}
    sim = Simulation(edges, sigs)
    sim.add_vehicle(["c", "d"], t=0)  # X: ocupa c y espera el rojo en n3 hasta t=70
    v1 = sim.add_vehicle(["b", "c", "d"], t=0)  # llega a n2 en t≈10, sin espacio en c
    sim.add_vehicle(["e", "c", "d"], t=60)  # Y: vuelve a llenar c en t≈70 (n2 en verde para e→c)
    sim.run(319)
    assert not [r for r in sim.gridlock_releases if r[2] == v1], "no se fuerza antes de 120 s continuos sin espacio"
    sim.run(400)
    (t_forced, _, _), = [r for r in sim.gridlock_releases if r[2] == v1]
    assert t_forced == pytest.approx(200 + GRIDLOCK_RELEASE_S, abs=0.5)


@pytest.mark.skipif(not (DATA / "network.geojson").exists(), reason="sin red real")
def test_red_real_no_se_atasca():
    from sim.scenario import build_scenario, summary
    # demanda saturada (150 % de la punta calibrada): es donde aparecían los bloqueos circulares
    sc = build_scenario(DATA, demand_mult=1.5, horizon_s=1800, seed=42)
    sc.sim.run(2100)
    done_2100 = summary(sc.sim)["trips_completed"]
    sc.sim.run(3600)
    s = summary(sc.sim)
    assert sc.sim.gridlock_releases, "el escenario sí ejercita la regla anti-bloqueo"
    assert s["trips_completed"] > done_2100 + 100, "sigue drenando después de que para la demanda"
    assert s["trips_pending"] < 0.05 * s["trips_started"]
