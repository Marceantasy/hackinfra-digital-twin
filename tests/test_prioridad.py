"""Tests de la prioridad semafórica (Fase 4, estrategia `prioridad`)."""
import pytest

from sim.emergency import run_trip
from sim.engine import PREEMPT_CLEAR_S, Edge, Signal, Simulation
from sim.scenario import ROOT, build_scenario

MOCK = ROOT / "data" / "mock"


def _cross() -> list[Edge]:
    # cruce n1: acceso principal a→b (O-P) y transversal c→d (N-S)
    return [Edge("a", "n0", "n1", 140, 1, 50), Edge("b", "n1", "n2", 140, 1, 50),
            Edge("c", "m0", "n1", 140, 1, 50), Edge("d", "n1", "m2", 140, 1, 50)]


def _sig() -> Signal:
    # a→b en rojo durante [0, 60): la fase verde es la transversal
    return Signal("n1", 90, [(60, {("c", "d")}), (30, {("a", "b")})])


def test_prioridad_da_verde_tras_despeje_y_vuelve_al_ciclo():
    sim = Simulation(_cross(), {"n1": _sig()})
    amb = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True)
    sim.run(200)
    t_free = sim.edges["a"].free_time_s + sim.edges["b"].free_time_s
    # sin prioridad esperaría hasta t=60; con prioridad, solo el despeje si llega en rojo
    assert sim.vehicles[amb].t_end - t_free <= PREEMPT_CLEAR_S + 1e-6
    assert sim.preempt == {}, "la prioridad se libera al cruzar"
    assert len(sim.preempt_log) == 1


def test_sin_prioridad_espera_el_rojo():
    sim = Simulation(_cross(), {"n1": _sig()})
    amb = sim.add_vehicle(["a", "b"], t=0, special="ambulancia")
    sim.run(200)
    assert sim.vehicles[amb].t_end == pytest.approx(60 + sim.edges["b"].free_time_s, abs=0.01)


def test_fila_delante_de_la_emergencia_tambien_avanza():
    """Decisión 0027: la emergencia puede pasar al frente de la fila, pero la fila sale igual con el verde forzado."""
    sim = Simulation(_cross(), {"n1": _sig()})
    cars = [sim.add_vehicle(["a", "b"], t=0) for _ in range(5)]
    sim.run(15)  # los autos esperan el rojo en la línea
    amb = sim.add_vehicle(["a", "b"], t=15, special="ambulancia", priority=True)
    sim.run(200)
    assert sim.vehicles[amb].t_end < 60, "no espera el verde normal de t=60"
    assert all(sim.vehicles[c].t_end is not None and sim.vehicles[c].t_end < 60 for c in cars), "la fila también sale con el verde forzado"


def test_transversal_espera_durante_la_prioridad():
    sim = Simulation(_cross(), {"n1": _sig()})
    sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True)
    side = sim.add_vehicle(["c", "d"], t=0)  # su fase normal está en verde, pero la prioridad la corta
    sim.run(200)
    (node, t_on, t_off), = sim.preempt_log
    side_cross = sim.vehicles[side].edge_log[0][2]
    assert not (t_on - PREEMPT_CLEAR_S - 1e-6 < side_cross < t_off - 1e-6), "no cruza mientras dura la prioridad"
    assert sim.vehicles[side].t_end is not None


def test_prioridad_en_escenario_reduce_demora_y_mide_costo():
    sc = build_scenario(MOCK, demand_mult=1.5, horizon_s=3600, seed=42)
    sc.sim.run(600)
    base = run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n10", "n12", "base")
    prio = run_trip(sc.sim, sc.net, sc.router, "ambulancia", "n10", "n12", "prioridad")
    assert prio["route"] == base["route"], "misma ruta: se aísla el efecto del semáforo"
    assert prio["delay_s"] <= base["delay_s"]
    assert prio["preempted_signals"] and prio["preempted_signals"][0]["node_id"] == "n11"
    assert {"trips_completed", "trips_pending", "total_delay_s"} <= prio["background"].keys()
