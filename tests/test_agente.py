from sim.agent import MAX_ADVANCE_S, Controller, follow_recommendation, recommend, signals_ahead
from sim.demand import Router
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT, build_scenario
from sim.sweep import default_trips


def _case():
    sc = build_scenario(ROOT / "data", horizon_s=3600)
    sc.sim.run(300)
    for _, o, d in default_trips(sc.net, sc.router):
        route = sc.router.route(o, d)
        if any(sc.net.edges[e].v in sc.sim.signals for e in route[1:-1]):
            return sc, o, d, route
    raise AssertionError("sin trayecto con semáforos")


def test_politica_nula_equivale_a_prioridad():
    sc, o, d, route = _case()
    corridor = corridor_of(sc.net, route)
    ref = measure_strategy(sc.sim, sc.net, sc.router, corridor, o, d, "prioridad")
    got = measure_strategy(sc.sim, sc.net, sc.router, corridor, o, d, "prioridad",
                           controller=Controller(lambda signals, rec: set()))
    assert got["delay_s"] == ref["delay_s"] and got["bg_total_delay_s"] == ref["bg_total_delay_s"]


def test_agente_llega_y_no_toca_la_simulacion_original():
    sc, o, d, route = _case()
    before = dict(sc.sim.preempt), sc.sim.t
    m = measure_strategy(sc.sim, sc.net, sc.router, corridor_of(sc.net, route), o, d, "prioridad",
                         controller=Controller(follow_recommendation))
    assert m["arrived"]
    assert (dict(sc.sim.preempt), sc.sim.t) == before


def test_verde_anticipado_vence():
    sc, _, _, route = _case()
    sim = sc.sim.copy()
    sim.add_vehicle(route, t=sim.t + 10_000, vid="e", priority=True)  # aún no entra: el verde no se consume
    first = signals_ahead(sim, "e")[0]["node"]
    ctl = Controller(lambda signals, rec: {first})
    t0 = sim.t
    ctl(sim, "e")
    assert sim.preempt[first][2] == "e"
    sim.run(t0 + MAX_ADVANCE_S)
    ctl(sim, "e")
    assert first not in sim.preempt


def test_recomienda_solo_con_fila_y_poco_margen():
    s = {"tipo": "ruta", "node": "n", "fila_ruta": 10, "despeje_estimado_s": 24, "eta_libre_s": 30}
    assert recommend([s]) == {"n"}
    assert recommend([{**s, "eta_libre_s": 200}]) == set()
    assert recommend([{**s, "fila_ruta": 0}]) == set()
    drain = {"tipo": "salida", "node": "m", "salida_ocupacion": 0.9}
    assert recommend([drain, {**drain, "node": "k", "salida_ocupacion": 0.6}]) == {"m"}


def test_vaciados_fuera_de_la_ruta_se_sueltan_al_llegar():
    sc, _, _, route = _case()
    sim = sc.sim.copy()
    sim.add_vehicle(route, t=sim.t, vid="e", priority=True)
    ctl = Controller(follow_recommendation)
    node = next(n for n in sim.signals if n not in {sim.edges[e].v for e in route})
    sim.preempt[node] = (sim._incoming[node][0], sim.t, "e")
    ctl.since[node] = sim.t
    sim.vehicles["e"].t_end = sim.t
    ctl(sim, "e")
    assert node not in sim.preempt
