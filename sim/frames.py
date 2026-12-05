"""Frames de simulación según el contrato de la decisión 0006.

Posición de un vehículo (modelo mesoscópico):
- en la cola: a `k × 7 m / pistas` de la línea de detención (k = posición en la fila);
- en movimiento: avanza a vmax desde que entró al arco, sin pasar la cola.
"""
from __future__ import annotations

import bisect

from sim.engine import VEH_LEN_M, Simulation
from sim.network import Network


def _point_at(net: Network, eid: str, dist_m: float) -> tuple[float, float]:
    coords, cum = net.geometry[eid], net.cumlen[eid]
    d = min(max(dist_m, 0.0), cum[-1])
    i = max(1, bisect.bisect_left(cum, d))
    i = min(i, len(cum) - 1)
    seg = cum[i] - cum[i - 1]
    r = 0.0 if seg <= 0 else (d - cum[i - 1]) / seg
    (x1, y1), (x2, y2) = coords[i - 1], coords[i]
    return x1 + (x2 - x1) * r, y1 + (y2 - y1) * r


def build_frame(sim: Simulation, net: Network, include_vehicles: bool = True) -> dict:
    edges_out = [{"edge_id": e.id, "occupancy": round(min(1.0, len(e.queue) / e.storage), 3), "queue": len(e.queue)}
                 for e in sim.edges.values()]
    vehicles_out = []
    if include_vehicles:
        qpos = {vid: k for e in sim.edges.values() for k, vid in enumerate(e.queue)}
        for veh in sim.vehicles.values():
            if veh.t_enter is None or veh.t_end is not None:
                continue
            e = sim.edges[veh.route[veh.idx]]
            spacing = VEH_LEN_M / e.lanes
            if veh.queued:
                dist, speed = e.length_m - qpos.get(veh.id, 0) * spacing, 0.0
            else:
                v_ms = e.maxspeed_kmh / 3.6
                dist = min((sim.t - veh.t_edge_enter) * v_ms, e.length_m - len(e.queue) * spacing)
                speed = v_ms
            lon, lat = _point_at(net, e.id, dist)
            vehicles_out.append({"id": veh.id, "lon": round(lon, 6), "lat": round(lat, 6),
                                 "speed": round(speed, 1), "special": veh.special})
    signals_out = [{"node_id": n, "phase": s.phase_at(sim.t), "preempt": n in sim.preempt}
                   for n, s in sim.signals.items()]
    return {"t": round(sim.t, 1), "edges": edges_out, "vehicles": vehicles_out, "signals": signals_out}
