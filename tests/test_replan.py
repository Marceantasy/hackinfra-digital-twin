"""E4: replanificar la ruta en el camino y aviso anticipado (decisión 0024)."""
from sim.emergency import make_replanner
from sim.engine import Edge, Signal, Simulation
from sim.network import Network


def _net() -> tuple[Simulation, Network]:
    """s → o, y de o dos caminos a d: por A (corto) o por B (un poco más largo). Con A atascado, conviene B."""
    xy = {"s": (-0.001, 0.0), "o": (0.0, 0.0), "A": (0.001, 0.001), "B": (0.001, -0.001), "d": (0.002, 0.0),
          "z": (0.003, 0.001), "x": (0.004, 0.001)}
    specs = [("so", "s", "o", 150), ("oA", "o", "A", 150), ("Ad", "A", "d", 150), ("oB", "o", "B", 170),
             ("Bd", "B", "d", 170), ("Az", "A", "z", 150), ("zx", "z", "x", 150)]
    edges = {i: Edge(i, u, v, L, 1, 50) for i, u, v, L in specs}
    net = Network(edges, {i: [xy[u], xy[v]] for i, u, v, _ in specs},
                  {i: [0.0, float(L)] for i, _, _, L in specs}, xy, {n: "none" for n in xy})
    for e in edges.values():
        net.out_edges.setdefault(e.u, []).append(e.id)
        net.in_edges.setdefault(e.v, []).append(e.id)
    sim = Simulation(list(edges.values()), {"z": Signal("z", 600, [(500, set()), (100, {("Az", "zx")})])})
    return sim, net


def _congest(sim: Simulation) -> None:
    for k in range(40):
        sim.add_vehicle(["oA", "Az", "zx"], t=k * 0.5)
    sim.run(100)
    assert len(sim.edges["oA"].queue) > 5


def test_replan_cambia_a_la_ruta_libre_cuando_la_planeada_se_atasca():
    sim, net = _net()
    _congest(sim)
    plain = sim.copy()
    plain.add_vehicle(["so", "oA", "Ad"], t=100, special="ambulancia", vid="e")
    plain.run(2000)
    sim.add_vehicle(["so", "oA", "Ad"], t=100, special="ambulancia", vid="e", replan=make_replanner(net))
    sim.run(2000)
    ve = sim.vehicles["e"]
    assert ve.n_replans == 1 and ve.route == ["so", "oB", "Bd"]
    assert ve.t_end is not None and ve.t_end < plain.vehicles["e"].t_end - 50


def test_replan_no_cambia_si_no_hay_ahorro():
    sim, net = _net()
    sim.add_vehicle(["so", "oA", "Ad"], t=0, special="ambulancia", vid="e", replan=make_replanner(net))
    sim.run(500)
    assert sim.vehicles["e"].n_replans == 0 and sim.vehicles["e"].route == ["so", "oA", "Ad"]


def test_replan_no_altera_la_copia_de_la_simulacion():
    sim, net = _net()
    _congest(sim)
    sim.add_vehicle(["so", "oA", "Ad"], t=100, special="ambulancia", vid="e", replan=make_replanner(net))
    cp = sim.copy()
    sim.run(2000)
    assert cp.vehicles["e"].route == ["so", "oA", "Ad"], "la ruta cambiada en `sim` no debe verse en la copia"
    cp.run(2000)
    assert cp.vehicles["e"].t_end == sim.vehicles["e"].t_end, "determinista: copia y original llegan igual"


def _queue_at_red() -> Simulation:
    """20 autos en la fila de `a` con rojo hasta t=80; la emergencia sale en t=60."""
    edges = [Edge("a", "n0", "n1", 100, 1, 50), Edge("b", "n1", "n2", 100, 1, 50)]
    sim = Simulation(edges, {"n1": Signal("n1", 100, [(80, set()), (20, {("a", "b")})])})
    for k in range(20):
        sim.add_vehicle(["a", "b"], t=k * 0.5)
    sim.run(30)
    return sim


def test_aviso_anticipado_vacia_la_fila_antes_de_la_salida():
    res = {}
    for lead in (0.0, 60.0):
        sim = _queue_at_red()
        sim.add_vehicle(["a", "b"], t=60, special="ambulancia", vid="e", priority=True, adapt=9.0, lead_s=lead)
        sim.run(600)
        res[lead] = sim.vehicles["e"].t_end - sim.vehicles["e"].t_spawn
    assert res[60.0] < res[0.0] - 5, res


def test_aviso_anticipado_cero_no_cambia_nada():
    a, b = _queue_at_red(), _queue_at_red()
    a.add_vehicle(["a", "b"], t=60, special="ambulancia", vid="e", priority=True, adapt=9.0)
    b.add_vehicle(["a", "b"], t=60, special="ambulancia", vid="e", priority=True, adapt=9.0, lead_s=0.0)
    a.run(600), b.run(600)
    assert a.vehicles["e"].t_end == b.vehicles["e"].t_end


def test_verde_propagado_vacia_el_arco_lleno_antes_de_que_llegue_la_emergencia():
    """b está lleno (su fila espera un rojo largo en n2) y la emergencia viene lejos: con `spill` el verde de n2 se
    fuerza apenas se detecta el arco lleno, no cuando la ETA lo pide, y la emergencia llega antes."""
    def build(spill: bool) -> Simulation:
        edges = [Edge("a", "n0", "n1", 1500, 1, 50), Edge("b", "n1", "n2", 40, 1, 50), Edge("c", "n2", "n3", 300, 1, 50)]
        sim = Simulation(edges, {"n2": Signal("n2", 1000, [(990, set()), (10, {("b", "c")})])})
        sim.gridlock_release_s = None
        for k in range(30):
            sim.add_vehicle(["a", "b", "c"], t=k)
        sim.add_vehicle(["a", "b", "c"], t=40, special="ambulancia", vid="e", priority=True, adapt=9.0, spill=spill)
        sim.run(1500)
        return sim
    sin, con = build(False), build(True)
    assert con.spill_log and not sin.spill_log
    assert con.vehicles["e"].t_end < sin.vehicles["e"].t_end - 5


def test_anticipada_ruteo_spill_es_una_estrategia_del_motor():
    from sim.emergency import CONTROLLED, PRIORITY, SMART_ROUTE, SPILL, STRATEGIES_READY, make_controller
    assert "anticipada_ruteo_spill" in STRATEGIES_READY + SPILL + PRIORITY + SMART_ROUTE + CONTROLLED
    assert make_controller("anticipada_ruteo_spill", 0.0)[0] is not None


def test_hold_retiene_los_afluentes_del_arco_lleno_y_los_suelta():
    """Desde `s` y `x` se entra a `b` (que está lleno por un rojo largo en n2): con `spill_hold` el afluente `x→b` queda
    retenido mientras `b` esté lleno, y la ruta de la emergencia (a→b→c) no se toca."""
    edges = [Edge("a", "n0", "n1", 300, 1, 50), Edge("x", "n9", "n1", 300, 1, 50), Edge("b", "n1", "n2", 40, 1, 50),
             Edge("c", "n2", "n3", 300, 1, 50)]
    sig = {"n1": Signal("n1", 60, [(30, {("a", "b")}), (30, {("x", "b")})]),
           "n2": Signal("n2", 1000, [(990, set()), (10, {("b", "c")})])}
    sim = Simulation(edges, sig)
    sim.gridlock_release_s = None
    for k in range(30):
        sim.add_vehicle(["a", "b", "c"], t=k)
    sim.add_vehicle(["a", "b", "c"], t=40, special="ambulancia", vid="e", priority=True, adapt=9.0, spill=True,
                    spill_hold=1.0)
    sim.run(60)
    assert sim.hold_log, "se retuvo el afluente"
    assert ("x", "b") in sim.dosed and ("a", "b") not in sim.dosed
