"""Verde anticipado justo a tiempo (Fase 4b, E1): margen proporcional a la distancia y recálculo en cada tramo."""
import statistics

import pytest

from sim import engine
from sim.engine import PREEMPT_CLEAR_S, Edge, Signal, Simulation

FASES = [100 + o for o in range(0, 90, 6)]


def _sim(rel: float = 0.0, const: float = 0.0, largo: float = 800, margen: float = 9.0, t_amb: float | None = 100):
    ed = [Edge("a", "n0", "n1", largo, 1, 50), Edge("b", "n1", "n2", largo, 1, 50), Edge("c", "n2", "n3", largo, 1, 50),
          Edge("x1", "m0", "n1", 300, 1, 50), Edge("y1", "n1", "m1", 300, 1, 50),
          Edge("x2", "k0", "n2", 300, 1, 50), Edge("y2", "n2", "k1", 300, 1, 50)]
    S = {"n1": Signal("n1", 90, [(45, {("a", "b")}), (45, {("x1", "y1")})]),
         "n2": Signal("n2", 90, [(45, {("b", "c")}), (45, {("x2", "y2")})])}
    sim = Simulation(ed, S, seed=1)
    sim.eta_error_rel, sim.eta_error_s = rel, const
    for k in range(60):
        sim.add_vehicle(["x1", "y1"], t=k * 5.0)
        sim.add_vehicle(["x2", "y2"], t=k * 5.0 + 2)
    for k in range(25):
        sim.add_vehicle(["a", "b", "c"], t=k * 11.0)
    amb = sim.add_vehicle(["a", "b", "c"], t=t_amb, special="ambulancia", priority=True, adapt=margen) if t_amb else None
    return sim, amb


def _demora(sim: Simulation, amb: str) -> float:
    v = sim.vehicles[amb]
    return v.t_end - v.t_spawn - sum(sim.edges[e].free_time_s for e in ("a", "b", "c"))


def _media(monkeypatch, *, rel=0.0, const=0.0, margen=9.0, unc=0.0, rearm=True) -> float:
    monkeypatch.setattr(engine, "ADAPT_UNCERT", unc)
    monkeypatch.setattr(engine, "ADAPT_REARM", rearm)
    out = []
    for t in FASES:
        sim, amb = _sim(rel, const, margen=margen, t_amb=t)
        sim.run(900)
        out.append(_demora(sim, amb))
    return statistics.mean(out)


def test_el_margen_crece_con_el_tiempo_que_falta(monkeypatch):
    monkeypatch.setattr(engine, "ADAPT_UNCERT", 0.1)
    sim, amb = _sim(t_amb=100)
    sim.run(100.5)
    veh = sim.vehicles[amb]
    margenes = []
    for j in (0, 1, 2):
        eta = sim._adapt_eta(veh, j)
        drain = sim._adapt_ahead(veh, j) * sim.edges[veh.route[j]].headway_s
        margenes.append(eta - drain - PREEMPT_CLEAR_S - sim._adapt_set_time(veh, j))
    assert margenes[0] < margenes[1] < margenes[2], margenes
    assert margenes[2] - margenes[0] == pytest.approx(0.1 * (sim._adapt_eta(veh, 2) - sim._adapt_eta(veh, 0)), abs=1e-6)


def test_el_recalculo_deja_un_solo_evento_vigente_por_cruce():
    sim, amb = _sim(rel=-0.25, t_amb=100)
    for t in (101, 130, 160, 190):
        sim.run(t)
        veh = sim.vehicles[amb]
        vivos = [a for _, _, k, a in sim._events if k == "adapt" and a[0] == amb and a[2] == veh.adapt_gen]
        assert len({a[1] for a in vivos}) == len(vivos), "no hay dos eventos vigentes para el mismo cruce"
        assert all(a[1] >= veh.idx for a in vivos)


def test_recalcular_ayuda_cuando_llega_antes_de_lo_previsto(monkeypatch):
    sin = _media(monkeypatch, rel=0.25, rearm=False)
    con = _media(monkeypatch, rel=0.25, rearm=True)
    assert con < sin and con <= PREEMPT_CLEAR_S + 5, (sin, con)


def test_margen_creciente_protege_mas_cuando_el_error_es_proporcional(monkeypatch):
    fijo = _media(monkeypatch, rel=0.25, margen=0.0, unc=0.0)
    creciente = _media(monkeypatch, rel=0.25, margen=0.0, unc=0.15)
    assert creciente < fijo, (fijo, creciente)


def test_la_eta_exacta_no_empeora_con_margen_creciente(monkeypatch):
    assert _media(monkeypatch, margen=3.0, unc=0.1) <= 2.5
    assert _media(monkeypatch, margen=0.0, unc=0.15) <= 2.5
