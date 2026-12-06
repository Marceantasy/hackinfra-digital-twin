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
    signals_out = []
    for n, s in sim.signals.items():
        pre = sim.preempt.get(n)  # prioridad activa: (acceso con verde forzado, inicio del verde, vehículo)
        signals_out.append({"node_id": n, "phase": s.phase_at(sim.t), "preempt": pre is not None,
                            "preempt_edge": pre[0] if pre else None,
                            "preempt_green": bool(pre and sim.t >= pre[1])})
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
SNAP_CROSS_M = 40.0  # si el motor ya cruzó un semáforo, el dibujo cruza ya (salto ≤ esto) para no verse pasando tarde
LATE_CATCHUP = 2.0  # y si está más lejos, se apura hasta 2× la velocidad del arco para llegar al cruce
QUEUE_CREEP_MAX = 0.6  # mientras la fila descarga, cada auto repta hasta 0,6 de puesto hacia el siguiente
ORDER_GAP = 0.8  # en una misma cuadra, nadie se dibuja a menos de 0,8 × (7 m / pistas) del que va adelante
STOP_LINE_M = 10.0  # los vehículos se detienen a esta distancia antes del cruce: detrás de la luz, que el frontend
#                     dibuja 9 m antes (LUZ_BACK_M en MapView.jsx). Si no, se verían parados en medio del cruce.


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
        t_arr = max(veh.t_edge_enter + e.length_m / (e.maxspeed_kmh / 3.6), sim.t)
        pre = sim.preempt.get(e.v)
        if pre is not None:  # prioridad activa: solo pasa el acceso de la emergencia, y recién terminado el despeje
            return pre[0] != e.id or t_arr < pre[1]
        sig = sim.signals.get(e.v)
        if sig is not None:
            return not sig.allows((e.id, nxt), t_arr)
        minor = sim.minor_edges is None or e.id in sim.minor_edges
        return e.v in sim.stops and minor

    @staticmethod
    def _creep(sim: Simulation, e) -> float:
        """Fracción de puesto que repta la fila mientras descarga (0 si la fila está detenida).
        La fila "fluye" si su cabeza salió hace menos de 1,5 intervalos de descarga."""
        if not e.queue:
            return 0.0
        hw = e.headway_s
        since = sim.t - (e.next_free_t - hw)  # tiempo desde la última salida de la cabeza
        if since < 0 or since > 1.5 * hw:
            return 0.0
        return QUEUE_CREEP_MAX * min(1.0, since / hw)  # avance proporcional: llega a 0,6 justo cuando sale el siguiente

    def _target(self, sim: Simulation, veh, qpos: dict, rank: int = 0,
                creep: float = 0.0) -> tuple[float, float | None, float]:
        """(distancia local del motor, punto local donde debe detenerse o None, velocidad del arco).
        `rank` = cuántos vehículos en movimiento van adelante en la misma cuadra (todavía sin llegar a la fila):
        cada uno se detiene detrás del anterior en vez de apilarse todos en la cola de la fila."""
        e = sim.edges[veh.route[veh.idx]]
        spacing = VEH_LEN_M / e.lanes
        v_e = e.maxspeed_kmh / 3.6
        line = max(0.0, e.length_m - min(STOP_LINE_M, 0.4 * e.length_m))  # línea de detención dibujada
        if veh.queued:
            local = max(0.0, line - max(0.0, qpos.get(veh.id, 0) - creep) * spacing)
            return local, local, v_e
        free = (sim.t - veh.t_edge_enter) * v_e
        if e.queue or self._will_stop(sim, veh, e):  # fila o rojo/pare/prioridad de otro: se detiene en su puesto
            cap = max(0.0, line - max(0.0, len(e.queue) + rank - creep) * spacing)
            return min(free, cap), cap, v_e
        return min(free, e.length_m), None, v_e

    def build(self, sim: Simulation, include_vehicles: bool = True) -> dict:
        frame = build_frame(sim, self.net, include_vehicles=False)
        if not include_vehicles:
            return frame
        dt = 0.0 if self._t is None or sim.t < self._t else sim.t - self._t
        self._t = sim.t
        qpos = {vid: k for e in sim.edges.values() for k, vid in enumerate(e.queue)}
        # vehículos en movimiento (aún sin llegar a la fila) por cuadra, en el orden en que entraron
        movers: dict[str, list] = {}
        for veh in sim.vehicles.values():
            if veh.t_enter is not None and veh.t_end is None and not veh.queued:
                movers.setdefault(veh.route[veh.idx], []).append(veh)
        rank = {}
        for lst in movers.values():
            lst.sort(key=lambda x: (x.t_edge_enter, x.id))
            for r, veh in enumerate(lst):
                rank[veh.id] = r
        creep_cache: dict[str, float] = {}
        prev_d: dict[str, float | None] = {}
        alive, out, active = set(), [], []
        eng_target: dict[str, float] = {}
        hold: dict[str, str] = {}  # nodo -> acceso cuya prioridad se sigue mostrando hasta que pase el dibujo
        for veh in sim.vehicles.values():
            if veh.t_enter is None or veh.t_end is not None:
                continue
            alive.add(veh.id)
            st = self._st.get(veh.id)
            eid = veh.route[veh.idx]
            prev_d[veh.id] = st[0] if st is not None else None
            if eid not in creep_cache:
                creep_cache[eid] = self._creep(sim, sim.edges[eid])
            args = (sim, veh, qpos, rank.get(veh.id, 0), creep_cache[eid])
            if st is None:
                cum = self._cum(sim, veh.route)
                local, stop_at, v_e = self._target(*args)
                st = self._st[veh.id] = [cum[veh.idx] + local, 0.0 if veh.queued else v_e, cum]
            cum = st[2]
            local, stop_at, v_e = self._target(*args)
            target = cum[veh.idx] + local
            d, v = st[0], st[1]
            gap = target - d
            # El motor ya cruzó el final del arco donde está el dibujo (el dibujo va unos metros atrás).
            # - Emergencia con prioridad: el motor libera la prioridad al cruzar, pero el mapa debe seguir
            #   mostrando su verde hasta que la emergencia DIBUJADA pase (`hold`, se aplica al final).
            # - Resto: si el cruce tiene semáforo, el dibujo cruza ya (salto ≤ SNAP_CROSS_M) o se apura, para no
            #   verse cruzando después de que la luz cambió.
            k_draw = min(max(0, bisect.bisect_right(cum, d) - 1), len(veh.route) - 1)
            late = False
            if k_draw < veh.idx:
                e_draw = sim.edges[veh.route[k_draw]]
                sig = sim.signals.get(e_draw.v)
                if sig is not None and veh.priority:
                    hold[e_draw.v] = e_draw.id  # su verde se sigue mostrando hasta que pase
                    late = True
                elif sig is not None and not sig.allows((e_draw.id, veh.route[k_draw + 1]), sim.t):
                    late = True  # la luz ya cambió: cruza ya (si está cerca) o se apura
                    if cum[k_draw + 1] - d <= SNAP_CROSS_M:
                        d = cum[k_draw + 1] + 0.05
                        v = max(v, 0.5 * v_e)
                        gap = target - d
            if gap <= 1e-6:  # alcanzó al motor: espera ahí (nunca retrocede ni lo adelanta)
                creep_v = QUEUE_CREEP_MAX * VEH_LEN_M / sim.edges[eid].lanes / sim.edges[eid].headway_s
                if veh.queued and creep_cache[eid] > 0:
                    v = min(v, creep_v)  # la fila está reptando: acompaña a su puesto en vez de frenar en seco
                else:
                    v = 0.0 if veh.queued or (stop_at is not None and local >= stop_at - 1e-6) else min(v, v_e)
            elif dt > 0:
                v_des = min((LATE_CATCHUP if late else CATCHUP) * v_e, v_e + FOLLOW_GAIN * gap)
                if stop_at is not None:  # frena con anticipación hacia donde tendrá que detenerse
                    v_des = min(v_des, (2 * BRAKE * max(0.0, cum[veh.idx] + stop_at - d)) ** 0.5)
                v = min(v + ACCEL * dt, v_des)
                d = min(d + v * dt, target)
            st[0], st[1] = d, v
            active.append((veh, st))
            eng_target[veh.id] = target  # posición del motor a lo largo de su ruta (para ordenar)
        # Orden en cada cuadra (A2): nadie se dibuja delante (ni encima) del que va antes en el motor.
        # Se agrupa por la cuadra donde está DIBUJADO cada vehículo (no por la del motor: si el de adelante ya
        # cruzó en el motor pero su dibujo sigue en esta cuadra, también cuenta) y se ordena por cuánto avanzó
        # cada uno en el motor, medido desde el inicio de esa cuadra.
        by_edge: dict[str, list] = {}
        for veh, st in active:
            cum = st[2]
            k_draw = min(max(0, bisect.bisect_right(cum, st[0]) - 1), len(veh.route) - 1)
            ahead = eng_target[veh.id] - cum[k_draw]  # avance del motor desde el inicio de la cuadra dibujada
            tie = (0, qpos[veh.id]) if veh.queued else (1, veh.t_edge_enter)
            by_edge.setdefault(veh.route[k_draw], []).append((-ahead, tie, veh.id, veh, st, k_draw))
        for eid, lst in by_edge.items():
            if len(lst) < 2:
                continue
            gap = ORDER_GAP * VEH_LEN_M / sim.edges[eid].lanes
            lst.sort(key=lambda it: it[:3])
            lead = None
            for _, _, _, veh, st, k_draw in lst:
                base = st[2][k_draw]
                local = st[0] - base
                if lead is not None and local > lead[0] - gap:
                    # se queda detrás del de adelante; si ya estaba más adelante (p. ej. recién llegó a esta
                    # cuadra), se queda quieto donde estaba en vez de retroceder
                    floor = prev_d.get(veh.id)
                    st[0] = max(base + lead[0] - gap, floor if floor is not None else -1e18)
                    local = st[0] - base
                    st[1] = min(st[1], lead[1]) if st[0] > (floor if floor is not None else -1e18) else 0.0
                lead = (local, st[1])
        # Mismo orden entre cuadras: si el de adelante (en el motor) aún se dibuja en la cuadra anterior, el de atrás no
        # puede estar dibujado más allá de él, aunque ya esté en la cuadra siguiente. Solo emergencias de la misma ruta.
        by_route: dict[tuple, list] = {}
        for veh, st in active:
            if veh.special:
                by_route.setdefault(tuple(veh.route), []).append((-eng_target[veh.id], veh.t_spawn, veh.id, veh, st))
        for lst in by_route.values():
            lst.sort(key=lambda it: it[:3])
            lead_d = None
            for _, _, _, veh, st in lst:
                if lead_d is not None and st[0] > lead_d - 1e-6:
                    floor = prev_d.get(veh.id)
                    st[0] = max(lead_d - 1e-6, floor if floor is not None else -1e18)
                    st[1] = min(st[1], 0.0) if floor is not None and st[0] <= floor else st[1]
                lead_d = st[0]
        for veh, st in active:
            d, v, cum = st
            k = min(max(0, bisect.bisect_right(cum, d) - 1), len(veh.route) - 1)
            lon, lat = _point_at(self.net, veh.route[k], d - cum[k])
            out.append({"id": veh.id, "lon": round(lon, 6), "lat": round(lat, 6),
                        "speed": round(v, 1), "special": veh.special})
        for vid in [v for v in self._st if v not in alive]:  # vehículos que terminaron o se purgaron
            del self._st[vid]
        frame["vehicles"] = out
        for sg in frame["signals"]:
            if sg["node_id"] in hold and not sg["preempt"]:
                sg.update(preempt=True, preempt_edge=hold[sg["node_id"]], preempt_green=True)
        return frame
