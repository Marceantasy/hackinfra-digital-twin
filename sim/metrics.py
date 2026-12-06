"""Métricas para comparar estrategias: ¿la emergencia gana y el taco se traslada? (Fase 4, decisión 0002).

`measure_strategy` corre una estrategia sobre una COPIA del estado (decisión 0010) y mide, en una
ventana fija desde que se lanza la emergencia:
- la emergencia: T_libre, T_real, demora, detenciones;
- el tráfico de fondo: viajes completados/pendientes y demora total (misma definición que /trip);
- **las calles transversales**: los accesos que llegan a los cruces del corredor sin ser parte de él
  (el lugar donde se acumula la fila cuando se le da verde a la emergencia);
- el corredor (arcos de la ruta base) y la red completa;
- las entradas forzadas del anti-bloqueo dentro de la ventana (limitación del modelo, PR #11).

El corredor y las transversales se definen con la **ruta base** (ruta estática), igual para todas
las estrategias, para comparar siempre las mismas calles.
"""
from __future__ import annotations

from dataclasses import dataclass

from sim.demand import Router
from sim.emergency import BG_WINDOW_S, MAX_TRIP_S, background_stats, inject_vehicle, plan_route
from sim.engine import Simulation
from sim.network import Network

SAMPLE_S = 5.0


@dataclass(frozen=True)
class Corridor:
    route: tuple[str, ...]  # arcos de la ruta base
    cross: tuple[str, ...]  # accesos transversales a los cruces del corredor


def corridor_of(net: Network, route: list[str]) -> Corridor:
    on_route = set(route)
    pairs = {(net.edges[e].u, net.edges[e].v) for e in route}
    nodes = [net.edges[e].v for e in route[:-1]]  # cruces que atraviesa la emergencia
    cross = []
    for n in nodes:
        for e in net.in_edges.get(n, []):
            ed = net.edges[e]
            if e in on_route or (ed.v, ed.u) in pairs:  # ni el corredor ni su contrasentido
                continue
            cross.append(e)
    return Corridor(tuple(route), tuple(dict.fromkeys(cross)))


def _queue(sim: Simulation, edges: tuple[str, ...]) -> int:
    return sum(len(sim.edges[e].queue) for e in edges)


def measure_strategy(sim: Simulation, net: Network, router: Router, corridor: Corridor, origin: str, dest: str,
                     strategy: str, vehicle_type: str = "ambulancia", window_s: float = BG_WINDOW_S,
                     vid: str = "emergencia", dose: tuple | None = None,
                     flush: tuple[int, float] | None = None, adapt: float | None = None, controller=None, lead_s: float | None = None) -> dict:
    t0 = sim.t
    route = plan_route(sim, net, router, origin, dest, strategy)
    sc = sim.copy()
    sc.purge_completed_s = None  # la medición necesita los viajes de la ventana completos
    n_rel0 = len(sc.gridlock_releases)
    inject_vehicle(sc, route, vehicle_type, strategy, vid, dose=dose, flush=flush, adapt=adapt, net=net, lead_s=lead_s)
    n_spill0, n_hold0 = len(sc.spill_log), len(sc.hold_log)
    n_flush0 = len(sc.flush_log)
    n_dose0 = len(sc.dose_log)

    cross_q, route_q, net_q = [], [], []
    all_edges = tuple(sc.edges)
    t = t0
    while t < t0 + window_s - 1e-9:
        if controller:
            controller(sc, vid)
        t = min(t + SAMPLE_S, t0 + window_s)
        sc.run(t)
        cross_q.append(_queue(sc, corridor.cross))
        route_q.append(_queue(sc, corridor.route))
        net_q.append(_queue(sc, all_edges))
    background = background_stats(sc, t0, t0 + window_s)
    releases = sum(1 for r in sc.gridlock_releases[n_rel0:] if r[0] <= t0 + window_s)
    while sc.vehicles[vid].t_end is None and sc.t < t0 + MAX_TRIP_S:
        if controller:
            controller(sc, vid)
        sc.run(sc.t + (SAMPLE_S if controller else 60))
    m = sc.trip_metrics(vid)
    n = max(len(cross_q), 1)
    return {
        "strategy": strategy, "vehicle_type": vehicle_type, "t_start": round(t0, 1),
        "origin": origin, "dest": dest, "route_edges": len(route),
        "t_free_s": m["t_free_s"], "t_real_s": m["t_real_s"], "delay_s": m["delay_s"], "stops": m["stops"],
        "arrived": sc.vehicles[vid].t_end is not None,
        "bg_trips_completed": background["trips_completed"], "bg_trips_pending": background["trips_pending"],
        "bg_total_delay_s": background["total_delay_s"],
        "cross_queue_mean": round(sum(cross_q) / n, 2), "cross_queue_max": max(cross_q, default=0),
        "route_queue_mean": round(sum(route_q) / n, 2), "net_queue_mean": round(sum(net_q) / n, 2),
        "gridlock_releases": releases, "replans": sc.vehicles[vid].n_replans,
        "spill_greens": len(sc.spill_log) - n_spill0, "holds": len(sc.hold_log) - n_hold0,
        "dosed_movements": len(sc.dose_log) - n_dose0,
        "flushed_signals": len(sc.flush_log) - n_flush0,
    }
