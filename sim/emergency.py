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
- `prioridad`: misma ruta estática + prioridad semafórica. Al entrar a un acceso con semáforo,
  ese acceso recibe verde (tras 4 s de despeje si estaba en rojo), los demás quedan en rojo y,
  cuando la emergencia cruza, el semáforo vuelve a su ciclo normal.
- `ruteo`: A* con colas, sin prioridad.
- `ruteo_prioridad`: ruta A* con colas + prioridad semafórica.
- `prioridad_vaciado`: ruta estática + prioridad semafórica + vaciado (decisión 0018): en los `FLUSH_K`
  semáforos por delante, el acceso de la ruta alarga su verde en `FLUSH_W × verde`.
- `vaciado_adaptativo`: ruta estática + prioridad semafórica anticipada (decisión 0020): el verde del acceso de la
  ruta se fuerza solo cuando hace falta, `ETA − fila × headway − margen`, en vez de al entrar al arco.
- `ola_verde`: pendiente.
"""
from __future__ import annotations

import math

import networkx as nx

from sim.demand import Router
from sim.engine import Simulation
from sim.network import Network

VEHICLE_TYPES: dict[str, dict] = {
    "ambulancia": {"units": 1},
    "bomberos": {"units": 2},
}
STRATEGIES_READY = ("base", "prioridad", "ruteo", "ruteo_prioridad", "prioridad_vaciado",
                    "vaciado_adaptativo")
SMART_ROUTE = ("ruteo", "ruteo_prioridad")  # eligen la ruta con A* y colas
PRIORITY = ("prioridad", "ruteo_prioridad", "prioridad_vaciado", "vaciado_adaptativo")  # reciben verde en los semáforos
FLUSH_K, FLUSH_W = 5, 0.6  # SUPUESTO: lo mejor medido (research/vaciado.md), con los mismos datos de la medición
STRATEGY_FLUSH = {"prioridad_vaciado": (FLUSH_K, FLUSH_W)}
ADAPT_MARGIN_S = 9.0  # SUPUESTO: elegido con las semillas 1-4 (research/adaptativo.md)
STRATEGY_ADAPT = {"vaciado_adaptativo": ADAPT_MARGIN_S}
BG_WINDOW_S = 900.0  # ventana fija para medir el efecto en el tráfico de fondo
MAX_TRIP_S = 3600.0


class TripError(ValueError):
    pass


def _expected_signal_wait(sim: Simulation, eid: str) -> float:
    """Espera media en rojo al llegar al final de `eid` con llegadas uniformes: r² / (2C)."""
    edge = sim.edges[eid]
    sig = sim.signals.get(edge.v)
    if sig is None:
        return 0.0
    green = sum(g for i, (g, _) in enumerate(sig.phases) if eid in sig._in_edges[i])
    red = max(0.0, sig.cycle_s - green)
    return red * red / (2 * sig.cycle_s)


def dynamic_cost(sim: Simulation, eid: str) -> float:
    e = sim.edges[eid]
    return e.free_time_s + len(e.queue) * e.headway_s + _expected_signal_wait(sim, eid)


def astar_route(sim: Simulation, net: Network, origin: str, dest: str) -> list[str] | None:
    """A* con el estado actual de las colas. Heurística: distancia en línea recta / velocidad máxima de la red."""
    vmax = max(e.maxspeed_kmh for e in net.edges.values()) / 3.6
    g = nx.DiGraph()
    for e in net.edges.values():
        w = dynamic_cost(sim, e.id)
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


def plan_route(sim: Simulation, net: Network, router: Router, origin: str, dest: str, strategy: str) -> list[str]:
    if strategy not in STRATEGIES_READY:
        raise NotImplementedError(f"La estrategia '{strategy}' todavía no está implementada")
    route = astar_route(sim, net, origin, dest) if strategy in SMART_ROUTE else router.route(origin, dest)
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
                   adapt: float | None = None) -> None:
    """Agrega la emergencia a `sim` con los atributos de su tipo y estrategia (misma lógica en copia y en vivo)."""
    flush = flush if flush is not None else STRATEGY_FLUSH.get(strategy)
    adapt = adapt if adapt is not None else STRATEGY_ADAPT.get(strategy)
    sim.add_vehicle(route, t=sim.t, special=vehicle_type, vid=vid, units=VEHICLE_TYPES[vehicle_type]["units"],
                    priority=strategy in PRIORITY, dose=dose, flush=flush, adapt=adapt)


def run_trip(sim: Simulation, net: Network, router: Router, vehicle_type: str, origin: str, dest: str,
             strategy: str = "base", vid: str | None = None) -> dict:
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
    inject_vehicle(sc, route, vehicle_type, strategy, vid)
    sc.run(t0 + BG_WINDOW_S)
    background = _background_stats(sc, t0, t0 + BG_WINDOW_S)
    while sc.vehicles[vid].t_end is None and sc.t < t0 + MAX_TRIP_S:
        sc.run(sc.t + 60)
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
        "waits": m["waits"], "slowest_edge": slow[0], "route": route,
        "route_coords": [list(c) for eid in route for c in net.geometry[eid]],
        "t_start": round(t0, 1), "background": background, "preempted_signals": preempted,
    }
