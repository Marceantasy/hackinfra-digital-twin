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


# ---------------------------------------------------------------------------------------------
# Movimiento suave para la demo en vivo
# ---------------------------------------------------------------------------------------------
# El motor es mesoscópico: un vehículo "corre" a vmax hasta la fila y se detiene en el acto, y en la fila
# avanza a saltos de 7 m cada vez que sale el de adelante (descarga de 2 s por auto y pista). Eso es
# correcto para medir demoras, pero en el mapa se ve como frenazos y avances erráticos.
# `SmoothFrames` dibuja cada vehículo persiguiendo su posición del motor con aceleración y frenado
# limitados, medido como distancia a lo largo de TODA su ruta (así no hay saltos al cambiar de arco).
# Nunca adelanta al motor (no cruza un rojo ni atraviesa la fila) y nunca retrocede.

ACCEL = 2.5  # m/s²  SUPUESTO: aceleración de un auto urbano
BRAKE = 4.0  # m/s²  SUPUESTO: frenado cómodo
CATCHUP = 1.3  # puede ir hasta 30 % sobre la velocidad del arco para alcanzar al motor
FOLLOW_GAIN = 0.5  # 1/s: cuánto acelera para cerrar la distancia con el motor cuando este no está detenido


class SmoothFrames:
    def __init__(self, net: Network) -> None:
        self.net = net
        self._st: dict[str, list] = {}  # vid -> [distancia dibujada en la ruta (m), velocidad (m/s), cum]
        self._t: float | None = None

    @staticmethod
    def _cum(sim: Simulation, route: list[str]) -> list[float]:
        acc = [0.0]
        for e in route:
            acc.append(acc[-1] + sim.edges[e].length_m)
        return acc

    @staticmethod
    def _will_stop(sim: Simulation, veh, e) -> bool:
        """¿Tendrá que detenerse al final de este arco? (fila, rojo a la hora estimada de llegada o pare)."""
        if e.queue:
            return True
        if veh.idx >= len(veh.route) - 1:  # último arco: sale de la red sin detenerse
            return False
        nxt = veh.route[veh.idx + 1]
        pre = sim.preempt.get(e.v)
        if pre is not None:
            return pre[0] != e.id  # con prioridad activa, solo pasa el acceso de la emergencia
        sig = sim.signals.get(e.v)
        if sig is not None:
            t_arr = veh.t_edge_enter + e.length_m / (e.maxspeed_kmh / 3.6)
            return not sig.allows((e.id, nxt), max(t_arr, sim.t))
        minor = sim.minor_edges is None or e.id in sim.minor_edges
        return e.v in sim.stops and minor

    def _target(self, sim: Simulation, veh, qpos: dict) -> tuple[float, float | None, float]:
        """(distancia local del motor, punto local donde debe detenerse o None, velocidad del arco)."""
        e = sim.edges[veh.route[veh.idx]]
        spacing = VEH_LEN_M / e.lanes
        v_e = e.maxspeed_kmh / 3.6
        if veh.queued:
            local = max(0.0, e.length_m - qpos.get(veh.id, 0) * spacing)
            return local, local, v_e
        free = (sim.t - veh.t_edge_enter) * v_e
        cap = max(0.0, e.length_m - len(e.queue) * spacing)
        stop_at = cap if self._will_stop(sim, veh, e) else None
        return min(free, cap), stop_at, v_e

    def build(self, sim: Simulation, include_vehicles: bool = True) -> dict:
        frame = build_frame(sim, self.net, include_vehicles=False)
        if not include_vehicles:
            return frame
        dt = 0.0 if self._t is None or sim.t < self._t else sim.t - self._t
        self._t = sim.t
        qpos = {vid: k for e in sim.edges.values() for k, vid in enumerate(e.queue)}
        alive, out = set(), []
        for veh in sim.vehicles.values():
            if veh.t_enter is None or veh.t_end is not None:
                continue
            alive.add(veh.id)
            st = self._st.get(veh.id)
            if st is None:
                cum = self._cum(sim, veh.route)
                local, stop_at, v_e = self._target(sim, veh, qpos)
                st = self._st[veh.id] = [cum[veh.idx] + local, 0.0 if veh.queued else v_e, cum]
            cum = st[2]
            local, stop_at, v_e = self._target(sim, veh, qpos)
            target = cum[veh.idx] + local
            d, v = st[0], st[1]
            gap = target - d
            if gap <= 1e-6:  # alcanzó al motor: espera ahí (nunca retrocede ni lo adelanta)
                v = 0.0 if veh.queued or (stop_at is not None and local >= stop_at - 1e-6) else min(v, v_e)
            elif dt > 0:
                v_des = min(CATCHUP * v_e, v_e + FOLLOW_GAIN * gap)
                if stop_at is not None:  # frena con anticipación hacia donde tendrá que detenerse
                    v_des = min(v_des, (2 * BRAKE * max(0.0, cum[veh.idx] + stop_at - d)) ** 0.5)
                v = min(v + ACCEL * dt, v_des)
                d = min(d + v * dt, target)
            st[0], st[1] = d, v
            k = min(max(0, bisect.bisect_right(cum, d) - 1), len(veh.route) - 1)
            lon, lat = _point_at(self.net, veh.route[k], d - cum[k])
            out.append({"id": veh.id, "lon": round(lon, 6), "lat": round(lat, 6),
                        "speed": round(v, 1), "special": veh.special})
        for vid in [v for v in self._st if v not in alive]:  # vehículos que terminaron o se purgaron
            del self._st[vid]
        frame["vehicles"] = out
        return frame
