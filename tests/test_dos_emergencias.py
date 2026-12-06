"""Varias emergencias en un mismo cruce (Fase 4b, B1; decisión 0022)."""
from sim.engine import PREEMPT_CLEAR_S, Edge, Signal, Simulation


def _x(length_a: float = 140) -> list[Edge]:
    # cruce n1 en X: a→b (O-P) y c→d (N-S)
    return [Edge("a", "n0", "n1", length_a, 1, 50), Edge("b", "n1", "n2", 140, 1, 50),
            Edge("c", "m0", "n1", 140, 1, 50), Edge("d", "n1", "m2", 140, 1, 50)]


def _sig_x() -> Signal:
    # N-S verde en [0, 60), O-P verde en [60, 90)
    return Signal("n1", 90, [(60, {("c", "d")}), (30, {("a", "b")})])


def _cruce(sim: Simulation, vid: str, eid: str) -> float:
    """Instante en que `vid` cruza la línea de detención de `eid`."""
    return next(t1 for e, _, t1 in sim.vehicles[vid].edge_log if e == eid)


def test_segunda_emergencia_no_espera_el_rojo_completo():
    """Bug de B1: la segunda llegaba por otro acceso con el cruce ocupado y esperaba su rojo (~64 s)."""
    sim = Simulation(_x(), {"n1": _sig_x()})
    a1 = sim.add_vehicle(["c", "d"], t=0, special="ambulancia", priority=True)
    a2 = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True)
    sim.run(300)
    t1, t2 = _cruce(sim, a1, "c"), _cruce(sim, a2, "a")
    assert t1 < t2, "la que llega antes pasa primero"
    assert t2 - t1 <= PREEMPT_CLEAR_S + 1.0, f"la segunda espera lo que cruza la primera + despeje, no el rojo: {t2 - t1:.1f} s"
    assert sim.preempt == {}


def test_llega_antes_la_que_tiene_menor_eta_aunque_pida_despues():
    """El cruce lo tiene una emergencia lejana; otra que llega mucho antes se lo quita y la lejana lo recupera."""
    sim = Simulation(_x(length_a=1400), {"n1": _sig_x()})  # el arco `a` tarda ~100 s
    lejana = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True)
    cercana = sim.add_vehicle(["c", "d"], t=50, special="ambulancia", priority=True)
    sim.run(400)
    tl, tc = _cruce(sim, lejana, "a"), _cruce(sim, cercana, "c")
    assert tc < tl
    assert tc - 50 <= sim.edges["c"].free_time_s + 1e-6 + 0.5, "la cercana no espera a la lejana"
    free_l = sim.edges["a"].free_time_s
    assert tl - free_l <= PREEMPT_CLEAR_S + 1.0, "la lejana tampoco pierde su prioridad"


def test_misma_cuadra_no_se_adelantan_y_la_segunda_conserva_prioridad():
    sim = Simulation(_x(), {"n1": _sig_x()})
    a1 = sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True)
    a2 = sim.add_vehicle(["a", "b"], t=5, special="ambulancia", priority=True)
    sim.run(300)
    t1, t2 = _cruce(sim, a1, "a"), _cruce(sim, a2, "a")
    assert t1 <= t2
    free = sim.edges["a"].free_time_s
    assert t2 - (5 + free) <= 2.0, "la segunda cruza casi sin demora: no vuelve al rojo normal"


def test_tres_emergencias_en_tres_accesos_sin_bloqueo():
    edges = [Edge("a", "n0", "n1", 140, 1, 50), Edge("c", "m0", "n1", 140, 1, 50), Edge("e", "k0", "n1", 140, 1, 50),
             Edge("b", "n1", "n2", 140, 1, 50), Edge("d", "n1", "m2", 140, 1, 50), Edge("f", "n1", "k2", 140, 1, 50)]
    sig = Signal("n1", 90, [(30, {("a", "b")}), (30, {("c", "d")}), (30, {("e", "f")})])
    sim = Simulation(edges, {"n1": sig})
    vids = [sim.add_vehicle(r, t=t, special="ambulancia", priority=True)
            for r, t in ((["e", "f"], 0), (["c", "d"], 0.5), (["a", "b"], 1))]
    sim.run(400)
    assert all(sim.vehicles[v].t_end is not None for v in vids)
    assert sim.preempt == {} and not sim._prio_wait
    first = _cruce(sim, vids[0], "e")
    last = max(_cruce(sim, vids[1], "c"), _cruce(sim, vids[2], "a"))
    assert last - first <= 2 * (sim.edges["a"].free_time_s) + 3 * PREEMPT_CLEAR_S, "esperan turno, no un ciclo entero"


def test_emergencia_que_se_rinde_o_termina_no_deja_cruce_tomado():
    sim = Simulation(_x(), {"n1": _sig_x()})
    sim.add_vehicle(["c", "d"], t=0, special="ambulancia", priority=True)
    sim.add_vehicle(["a", "b"], t=0, special="ambulancia", priority=True)
    sim.add_vehicle(["a", "b"], t=1)  # un auto normal detrás
    sim.run(300)
    assert sim.preempt == {} and not sim._prio_wait
    assert all(v.t_end is not None for v in sim.vehicles.values())


def _prioridad_invertida(margen: float):
    import sim.engine as eng
    old, eng.PRIO_STEAL_MARGIN_S = eng.PRIO_STEAL_MARGIN_S, margen
    try:
        edges = [Edge("a", "n0", "n1", 100, 1, 50), Edge("b", "n1", "n2", 140, 1, 50),
                 Edge("c", "m0", "n1", 140, 1, 50), Edge("d", "n1", "m2", 140, 1, 50)]
        sim = Simulation(edges, {"n1": _sig_x()})
        primera = sim.add_vehicle(["c", "d"], t=0, special="ambulancia", priority=True)  # pide primero, llega a ~10,1 s
        segunda = sim.add_vehicle(["a", "b"], t=1, special="ambulancia", priority=True)  # pide después, pero llega a ~8,2 s
        sim.run(300)
        return sim, primera, segunda
    finally:
        eng.PRIO_STEAL_MARGIN_S = old


def test_pasa_primero_la_que_llega_antes_aunque_pida_despues_por_menos_del_despeje():
    """G4: con 1,9 s de ventaja (< PREEMPT_CLEAR_S) la que llega antes se queda el cruce; la otra espera su turno."""
    sim, primera, segunda = _prioridad_invertida(0.5)
    assert _cruce(sim, segunda, "a") < _cruce(sim, primera, "c")
    assert sim.preempt == {} and not sim._prio_wait


def test_orden_por_eta_pierde_menos_que_orden_de_pedido():
    nueva, p1, s1 = _prioridad_invertida(0.5)
    vieja, p0, s0 = _prioridad_invertida(PREEMPT_CLEAR_S)
    total = lambda sim, a, b: sim.vehicles[a].t_end + sim.vehicles[b].t_end
    assert total(nueva, p1, s1) < total(vieja, p0, s0) - 1.0
