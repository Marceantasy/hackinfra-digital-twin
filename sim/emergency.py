"""Vehículos de emergencia: tipos, ruteo y medición del viaje (Fase 3, decisiones 0002 y 0005).

- Tipos: `ambulancia` (1 unidad de espacio) y `bomberos` (2 unidades: ocupa el doble en la cola).
- Ruteo:
    * estático: camino más corto por tiempo libre (lo que haría un GPS sin tráfico);
    * A* dinámico: costo = tiempo libre + fila actual × headway + espera esperada en rojo.
- `run_trip` mide el viaje sobre una COPIA del estado (decisión 0010), así que la simulación en
  vivo no se altera. Como el motor es determinista, si después se inyecta el mismo vehículo en
  la simulación en vivo, el resultado es idéntico.

Estrategias:
- `base`: ruta estática, la emergencia espera como cualquier auto (escenario actual).
- `base_rojo` (decisión 0028): la base realista, como un GPS con tráfico (ruta A* con colas, sin prioridad); en rojo la emergencia pasa al frente de la fila, espera
  `RED_RUN_S` en la línea (o hasta el verde, si llega antes) y cruza. No fuerza el verde ni detiene a los demás.
- `prioridad`: misma ruta estática + prioridad semafórica. Al entrar a un acceso con semáforo,
  ese acceso recibe verde (tras 4 s de despeje si estaba en rojo), los demás quedan en rojo y,
  cuando la emergencia cruza, el semáforo vuelve a su ciclo normal.
- `ruteo`: A* con colas, sin prioridad.
- `ruteo_prioridad`: ruta A* con colas + prioridad semafórica.
- `prioridad_vaciado`: ruta estática + prioridad semafórica + vaciado (decisión 0018): en los `FLUSH_K`
  semáforos por delante, el acceso de la ruta alarga su verde en `FLUSH_W × verde`.
- `vaciado_adaptativo`: ruta estática + prioridad semafórica anticipada (decisión 0020): el verde del acceso de la
  ruta se fuerza solo cuando hace falta, `ETA − fila × headway − margen`, en vez de al entrar al arco.
- `anticipada_ruteo`: la mejor regla medida (research/informe-agente-vs-deterministas.md): ruta A* con colas +
  prioridad semafórica + la regla de verde anticipado de `sim/agent.py` (`Controller` con `follow_recommendation`).
- `agente_ruteo`: igual, pero decide Velum Labs sobre esa recomendación (empata con la regla, no la supera). Sin
  `VELUM_API_KEY`, o ante un error de la API, se aplica la regla.
- `ruteo_replan`, `ruteo_prioridad_replan`, `adaptativo_ruteo`, `adaptativo_ruteo_replan` (E4): como sus
  nombres, y con `replan` la ruta A* se recalcula al llegar a cada línea de detención y cada `REPLAN_S` mientras
  espera en la fila; se cambia solo si la ruta nueva ahorra al menos `REPLAN_MIN_S` y `REPLAN_GAIN` del costo.
- `adaptativo_ruteo_spill` (E4): `adaptativo_ruteo` + verde propagado: si un arco de la ruta por delante está lleno, se
  fuerza el verde al final de ese arco para que se vacíe (la fila no avanza aunque haya verde si no hay espacio aguas abajo).
- `anticipada_ruteo_spill` (E4, la mejor medida en bloqueo, decisión 0024): `anticipada_ruteo` + verde propagado.
- `ola_verde`: pendiente.
"""
from __future__ import annotations

import copy
import math

import networkx as nx

from sim.demand import Router
from sim.engine import Simulation
from sim.network import Network

VEHICLE_TYPES: dict[str, dict] = {
    "ambulancia": {"units": 1},
    "bomberos": {"units": 2},
}
STRATEGIES_READY = ("base", "base_rojo", "prioridad", "ruteo", "ruteo_prioridad", "prioridad_vaciado",
                    "vaciado_adaptativo", "anticipada_ruteo", "agente_ruteo", "ruteo_replan", "ruteo_prioridad_replan",
                    "adaptativo_ruteo", "adaptativo_ruteo_replan", "adaptativo_ruteo_spill", "anticipada_ruteo_spill")
SMART_ROUTE = ("base_rojo", "ruteo", "ruteo_prioridad", "anticipada_ruteo", "agente_ruteo", "ruteo_replan", "ruteo_prioridad_replan",
               "adaptativo_ruteo", "adaptativo_ruteo_replan", "adaptativo_ruteo_spill",
               "anticipada_ruteo_spill")  # eligen la ruta con A* y colas
REPLAN = ("ruteo_replan", "ruteo_prioridad_replan", "adaptativo_ruteo_replan")  # además la recalculan en el camino
PRIORITY = ("prioridad", "ruteo_prioridad", "prioridad_vaciado", "vaciado_adaptativo", "anticipada_ruteo",
            "agente_ruteo", "ruteo_prioridad_replan", "adaptativo_ruteo", "adaptativo_ruteo_replan",
            "adaptativo_ruteo_spill", "anticipada_ruteo_spill")  # reciben verde en los semáforos
CONTROLLED = ("anticipada_ruteo", "agente_ruteo", "anticipada_ruteo_spill")  # además de la prioridad, un `Controller` adelanta verdes
CONTROL_STEP_S = 5.0  # (implementación, no del modelo) cada cuánto se llama al controlador (él decide cada INTERVAL_S = 10 s)
REPLAN_GAIN = 0.15  # SUPUESTO (E4): la ruta nueva debe ahorrar al menos esta fracción del costo restante...
REPLAN_MIN_S = 20.0  # SUPUESTO (E4): ...y al menos esto (s), para no oscilar entre rutas parecidas
LEAD_S = 0.0  # SUPUESTO (E4): aviso antes de la salida (s) para el verde anticipado; 0 = sin aviso (comportamiento previo)
FLUSH_K, FLUSH_W = 5, 0.6  # SUPUESTO: lo mejor medido (research/vaciado.md), con los mismos datos de la medición
# Decisión 0028: la base realista. SUPUESTO sin fuente: la emergencia frena en la línea, verifica el cruce y sigue, ~8 s
# (sensibilidad de la pausa en decisions/0028). `base` (respeta el rojo) queda como el escenario normativo.
RED_RUN_S = 8.0
STRATEGY_RED_RUN = {"base_rojo": RED_RUN_S}
STRATEGY_FLUSH = {"prioridad_vaciado": (FLUSH_K, FLUSH_W)}
ADAPT_MARGIN_S = 9.0  # SUPUESTO: elegido con las semillas 1-4 (research/adaptativo.md)
STRATEGY_ADAPT = {"vaciado_adaptativo": ADAPT_MARGIN_S, "adaptativo_ruteo": ADAPT_MARGIN_S,
                  "adaptativo_ruteo_replan": ADAPT_MARGIN_S, "adaptativo_ruteo_spill": ADAPT_MARGIN_S}
SPILL = ("adaptativo_ruteo_spill", "anticipada_ruteo_spill")  # además propagan el verde al final de los arcos llenos de la ruta
BG_WINDOW_S = 900.0  # ventana fija para medir el efecto en el tráfico de fondo
MAX_TRIP_S = 3600.0


class TripError(ValueError):
    pass


def make_controller(strategy: str, anchor: float, live: bool = False):
    """`Controller` de la estrategia (o None). `anchor` = instante de la inyección: fija la grilla de llamadas, así la
    copia medida y la simulación en vivo toman las mismas decisiones. `live`: el agente solo repite
    decisiones en caché y, si falta una, sigue la regla. Devuelve (controlador, aviso o None)."""
    if strategy not in CONTROLLED:
        return None, None
    from sim.agent import Controller, VelumPolicy, follow_recommendation

    note, policy = None, follow_recommendation
    if strategy == "agente_ruteo":
        try:
            policy = VelumPolicy()
            policy.cache_only = live  # en vivo el servidor no espera a la red: lo medido ya quedó en la caché
        except RuntimeError as exc:  # sin key: se usa la regla
            note = f"{exc}; se aplica la regla anticipada"
    ctl = Controller(policy)
    ctl.anchor = anchor
    return ctl, note


def advance(sim: Simulation, until: float, controllers: dict) -> None:
    """Avanza `sim` hasta `until` llamando a cada controlador en su grilla (anchor + k·CONTROL_STEP_S)."""
    def on_grid(c) -> bool:
        k = (sim.t - c.anchor) / CONTROL_STEP_S
        return k >= -1e-9 and abs(k - round(k)) < 1e-6

    while True:
        for vid in [v for v in controllers if v not in sim.vehicles]:  # ya purgado de la memoria: terminó hace rato
            del controllers[vid]
        for vid, c in controllers.items():
            if on_grid(c):
                c(sim, vid)
        if sim.t >= until - 1e-9:
            return
        nxt = until
        for vid, c in controllers.items():
            if sim.vehicles[vid].t_end is None or c.since:
                nxt = min(nxt, c.anchor + CONTROL_STEP_S * (math.floor((sim.t - c.anchor) / CONTROL_STEP_S + 1e-6) + 1))
        sim.run(nxt)


def _expected_signal_wait(sim: Simulation, eid: str) -> float:
    """Espera media en rojo al llegar al final de `eid` con llegadas uniformes: r² / (2C)."""
    edge = sim.edges[eid]
    sig = sim.signals.get(edge.v)
    if sig is None:
        return 0.0
    green = sum(g for i, (g, _) in enumerate(sig.phases) if eid in sig._in_edges[i])
    red = max(0.0, sig.cycle_s - green)
    return red * red / (2 * sig.cycle_s)


# Calibración del A* (rama calibrar-astar). Valores por defecto = comportamiento anterior.
# SIGNAL_WAIT_PRIORITY: factor de la espera esperada en rojo cuando la estrategia recibe verde (0 = no se cobra).
# ASTAR_MARGIN: el A* solo deja la ruta estática si su costo baja más de esta fracción (0 = siempre la mejor).
SIGNAL_WAIT_PRIORITY = 1.0
ASTAR_MARGIN = 0.0
# Referencia `base_rojo` (decisión 0029): el GPS más fuerte que probamos es el A* que NO cobra la espera de semáforo, porque esa
# ambulancia cruza en rojo tras una pausa corta; cobrar la espera completa sobreestimaba el costo y elegía rodeos peores
# (`research/referencia-calibrada-*.csv`). 1.0 = el A* de antes.
REFERENCE_SIGNAL_WAIT = 0.0


def dynamic_cost(sim: Simulation, eid: str, signal_wait: float = 1.0) -> float:
    e = sim.edges[eid]
    return e.free_time_s + len(e.queue) * e.headway_s + signal_wait * _expected_signal_wait(sim, eid)


def astar_route(sim: Simulation, net: Network, origin: str, dest: str, exclude: frozenset = frozenset(),
                signal_wait: float = 1.0) -> list[str] | None:
    """A* con el estado actual de las colas. Heurística: distancia en línea recta / velocidad máxima de la red.
    `exclude`: arcos que no se pueden usar (p. ej. el contrasentido al replanificar)."""
    vmax = max(e.maxspeed_kmh for e in net.edges.values()) / 3.6
    g = nx.DiGraph()
    for e in net.edges.values():
        if e.id in exclude:
            continue
        w = dynamic_cost(sim, e.id, signal_wait)
        if not g.has_edge(e.u, e.v) or g[e.u][e.v]["w"] > w:
            g.add_edge(e.u, e.v, w=w, id=e.id)

    def h(a: str, b: str) -> float:
        (x1, y1), (x2, y2) = net.node_xy[a], net.node_xy[b]
        k = math.cos(math.radians((y1 + y2) / 2))
        return math.hypot((x2 - x1) * k, y2 - y1) * 111_320 / vmax

    try:
        nodes = nx.astar_path(g, origin, dest, heuristic=h, weight="w")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None
    return [g[a][b]["id"] for a, b in zip(nodes, nodes[1:])] or None


def make_replanner(net: Network):
    """Función de replanificación para el motor (E4): desde el final del arco actual hasta el destino, con las colas de
    ahora. Devuelve la cola nueva de la ruta solo si ahorra `REPLAN_MIN_S` y `REPLAN_GAIN` del costo de la actual."""
    def replan(sim: Simulation, veh) -> list[str] | None:
        if veh.idx >= len(veh.route) - 1:
            return None
        cur = sim.edges[veh.route[veh.idx]]
        old = veh.route[veh.idx + 1:]
        back = frozenset(e.id for e in net.edges.values() if e.u == cur.v and e.v == cur.u)  # sin media vuelta
        new = astar_route(sim, net, cur.v, sim.edges[veh.route[-1]].v, exclude=back)
        if not new or new == old:
            return None
        c_old = sum(dynamic_cost(sim, e) for e in old)
        c_new = sum(dynamic_cost(sim, e) for e in new)
        return new if c_old - c_new >= max(REPLAN_MIN_S, REPLAN_GAIN * c_old) else None
    return replan


def plan_route(sim: Simulation, net: Network, router: Router, origin: str, dest: str, strategy: str) -> list[str]:
    if strategy not in STRATEGIES_READY:
        raise NotImplementedError(f"La estrategia '{strategy}' todavía no está implementada")
    if strategy in SMART_ROUTE:
        sw = SIGNAL_WAIT_PRIORITY if strategy in PRIORITY else REFERENCE_SIGNAL_WAIT if strategy == "base_rojo" else 1.0
        route = astar_route(sim, net, origin, dest, signal_wait=sw)
        if route and ASTAR_MARGIN > 0 and strategy in PRIORITY:
            fixed = router.route(origin, dest)
            if fixed and fixed != route:
                c_fixed = sum(dynamic_cost(sim, e, sw) for e in fixed)
                c_new = sum(dynamic_cost(sim, e, sw) for e in route)
                if c_new > (1 - ASTAR_MARGIN) * c_fixed:
                    route = fixed
    else:
        route = router.route(origin, dest)
    if not route:
        raise TripError(f"No hay ruta entre {origin} y {dest}")
    return route


def _background_stats(sim: Simulation, t0: float, t1: float) -> dict:
    completed, pending, total_delay = 0, 0, 0.0
    for v in sim.vehicles.values():
        if v.special is not None or v.t_spawn > t1:
            continue
        t_free = sum(sim.edges[e].free_time_s for e in v.route)
        if v.t_end is not None and v.t_end <= t1:
            if v.t_end > t0:
                completed += 1
                total_delay += max(0.0, (v.t_end - v.t_spawn) - t_free)
        else:
            pending += 1
            total_delay += max(0.0, (t1 - v.t_spawn) - t_free)
    return {"trips_completed": completed, "trips_pending": pending, "total_delay_s": round(total_delay, 1)}


background_stats = _background_stats  # API pública (la usa sim/metrics.py); misma firma


def inject_vehicle(sim: Simulation, route: list[str], vehicle_type: str, strategy: str, vid: str,
                   dose: tuple | None = None, flush: tuple[int, float] | None = None,
                   adapt: float | None = None, net: Network | None = None, lead_s: float | None = None) -> None:
    """Agrega la emergencia a `sim` con los atributos de su tipo y estrategia (misma lógica en copia y en vivo)."""
    flush = flush if flush is not None else STRATEGY_FLUSH.get(strategy)
    adapt = adapt if adapt is not None else STRATEGY_ADAPT.get(strategy)
    lead = LEAD_S if lead_s is None else lead_s
    replan = make_replanner(net) if strategy in REPLAN else None
    if strategy in REPLAN and net is None:
        raise ValueError(f"La estrategia '{strategy}' necesita la red (net) para replanificar")
    # la salida es lead_s después del aviso, igual en todas las estrategias (misma comparación)
    sim.add_vehicle(route, t=sim.t + lead, special=vehicle_type, vid=vid, units=VEHICLE_TYPES[vehicle_type]["units"],
                    priority=strategy in PRIORITY, dose=dose, flush=flush, adapt=adapt, replan=replan, lead_s=lead,
                    spill=strategy in SPILL, red_run=STRATEGY_RED_RUN.get(strategy))


def run_trip(sim: Simulation, net: Network, router: Router, vehicle_type: str, origin: str, dest: str,
             strategy: str = "base", vid: str | None = None, live_controllers: dict | None = None,
             lead_s: float | None = None) -> dict:
    """Mide un viaje de emergencia sobre una copia de `sim`. La demanda de fondo ya debe estar agendada."""
    if vehicle_type not in VEHICLE_TYPES:
        raise TripError(f"Tipo de vehículo desconocido: {vehicle_type}")
    if origin == dest:
        raise TripError("Origen y destino son el mismo cruce")
    route = plan_route(sim, net, router, origin, dest, strategy)
    vid = vid or f"{vehicle_type}_{len(sim.vehicles)}"
    t0 = sim.t

    sc = sim.copy()
    sc.purge_completed_s = None  # la medición necesita los viajes de la ventana completos
    inject_vehicle(sc, route, vehicle_type, strategy, vid, net=net, lead_s=lead_s)
    # los controladores de las emergencias ya en vivo siguen actuando en la copia (se copian con su estado)
    ctls = copy.deepcopy(live_controllers) if live_controllers else {}
    ctl, note = make_controller(strategy, t0)
    if ctl:
        ctls[vid] = ctl
    advance(sc, t0 + BG_WINDOW_S, ctls)
    background = _background_stats(sc, t0, t0 + BG_WINDOW_S)
    while sc.vehicles[vid].t_end is None and sc.t < t0 + MAX_TRIP_S:
        advance(sc, sc.t + (CONTROL_STEP_S if ctls else 60), ctls)
    veh = sc.vehicles[vid]
    if veh.t_end is None:
        raise TripError(f"El vehículo no llegó en {MAX_TRIP_S:.0f} s (posible bloqueo de la red)")

    m = sc.trip_metrics(vid)
    preempted = [{"node_id": n, "t_start": round(a, 1), "t_end": round(b, 1)}
                 for n, a, b in sc.preempt_log if a >= t0 - 1e-6]
    slow = max(veh.edge_log, key=lambda x: (x[2] - x[1]) - sc.edges[x[0]].free_time_s)
    return {
        "strategy": strategy, "vehicle_type": vehicle_type, "vehicle_id": vid,
        "t_free_s": m["t_free_s"], "t_real_s": m["t_real_s"], "delay_s": m["delay_s"], "stops": m["stops"],
        "waits": m["waits"], "slowest_edge": slow[0],
        # cuándo entró y salió de cada cuadra (s desde la salida): el frontend anima la base con los tiempos reales
        "edge_times": [[eid, round(a - t0, 1), round(b - t0, 1)] for eid, a, b in veh.edge_log], "route": route, "replans": veh.n_replans,
        "route_taken": list(veh.route),
        "route_coords": [list(c) for eid in route for c in net.geometry[eid]],
        "t_start": round(t0, 1), "background": background, "preempted_signals": preempted,
        **({"controller": _controller_info(ctl, note)} if ctl else {}),
    }


def _controller_info(ctl, note: str | None) -> dict:
    pol = ctl.policy
    info = {"kind": "agente" if hasattr(pol, "decisions") else "regla"}
    if hasattr(pol, "decisions"):
        info.update(decisions=pol.decisions, changed=pol.changed, errors=pol.errors)
    if note:
        info["fallback"] = note
    return info
