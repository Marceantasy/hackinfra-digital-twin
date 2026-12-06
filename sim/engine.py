"""Motor mesoscópico de eventos discretos (decisiones 0003 y 0005).

Modelo por arco ("point queue" con capacidad de almacenamiento):
- Un vehículo que entra a un arco llega a la línea de detención después de `largo / vmax`
  (tiempo libre) y se pone en la cola FIFO del arco.
- La cabeza de la cola descarga hacia el siguiente arco de su ruta solo si:
    1. el movimiento (arco_entrada, arco_salida) tiene verde (si el nodo tiene semáforo),
    2. el pare ya se cumplió (detención mínima),
    3. se respeta el headway de saturación (~2 s / pista),
    4. el siguiente arco tiene espacio: `count < storage` (spillback).
- Capacidad de almacenamiento = largo × pistas ÷ 7 m.

El estado completo vive en `Simulation`, incluido el RNG, así que `sim.copy()` (deepcopy)
permite correr estrategias distintas desde exactamente el mismo tráfico (decisión 0010).

Pare y ceda el paso aplican solo a los accesos secundarios (`minor_edges`); si no se entrega
esa información, el pare aplica a todos los accesos y el ceda el paso no exige nada.
Grafo desde network.geojson: `sim/network.py`. Demanda: `sim/demand.py`. Frames: `sim/frames.py`.
"""
from __future__ import annotations

import copy
import heapq
import random
from collections import deque
from dataclasses import dataclass, field

VEH_LEN_M = 7.0
SAT_HEADWAY_S = 2.0  # por pista
STOP_MIN_S = 2.0
GIVE_WAY_RETRY_S = 1.0
PREEMPT_CLEAR_S = 4.0  # amarillo + todo rojo antes de dar verde a la emergencia
# SUPUESTO: sin fuente; SUMO usa 300 s (time-to-teleport). 120 s rompe los ciclos sin alterar el flujo normal.
GRIDLOCK_RELEASE_S = 120.0  # sin espacio aguas abajo por más de esto ⇒ se fuerza la entrada (anti-bloqueo circular)
EPS = 1e-9

Movement = tuple[str, str]  # (edge_id entrada, edge_id salida)


@dataclass
class Edge:
    id: str
    u: str
    v: str
    length_m: float
    lanes: int = 1
    maxspeed_kmh: float = 50.0
    storage: int = 0
    queue: deque = field(default_factory=deque)  # ids de vehículos detenidos en la línea
    count: int = 0  # espacio ocupado en el arco, en unidades de auto (en movimiento + en cola)
    next_free_t: float = 0.0  # próximo instante en que la cabeza puede descargar (headway)
    waiters: set = field(default_factory=set)  # arcos aguas arriba bloqueados por spillback
    origin_queue: deque = field(default_factory=deque)  # vehículos esperando entrar a la red por este arco

    def __post_init__(self) -> None:
        if not self.storage:
            self.storage = max(1, int(self.length_m * self.lanes // VEH_LEN_M))

    @property
    def free_time_s(self) -> float:
        return self.length_m / (self.maxspeed_kmh / 3.6)

    @property
    def headway_s(self) -> float:
        return SAT_HEADWAY_S / self.lanes


@dataclass
class Signal:
    """Semáforo de tiempo fijo. `phases` = [(green_s, {movimientos})]; el resto del ciclo es todo rojo."""

    node: str
    cycle_s: float
    phases: list[tuple[float, set[Movement]]]
    offset_s: float = 0.0

    def __post_init__(self) -> None:
        # Movimientos que no aparecen en ninguna fase heredan el verde de su arco de entrada
        # (robustez ante signals.json incompletos, por ejemplo giros no listados).
        self._listed = set().union(*(m for _, m in self.phases)) if self.phases else set()
        self._in_edges = [{a for a, _ in m} for _, m in self.phases]

    def _in_phase(self, mov: Movement, i: int) -> bool:
        movs = self.phases[i][1]
        return mov in movs or (mov not in self._listed and mov[0] in self._in_edges[i])

    def phase_at(self, t: float) -> int | None:
        x = (t - self.offset_s + EPS) % self.cycle_s  # tolera el redondeo en el borde de fase
        acc = 0.0
        for i, (g, _) in enumerate(self.phases):
            if x < acc + g:
                return i
            acc += g
        return None

    def allows(self, mov: Movement, t: float) -> bool:
        i = self.phase_at(t)
        return i is not None and self._in_phase(mov, i)

    def next_green(self, mov: Movement, t: float) -> float | None:
        """Primer instante >= t en que `mov` tiene verde (None si nunca lo tiene)."""
        base = t - ((t - self.offset_s) % self.cycle_s)
        for k in range(2):
            acc = 0.0
            for i, (g, _) in enumerate(self.phases):
                start = base + k * self.cycle_s + acc
                if self._in_phase(mov, i) and start + g > t + EPS:
                    return max(start, t)
                acc += g
        return None


def _copy_edge(e: "Edge") -> "Edge":
    n = copy.copy(e)
    n.queue = deque(e.queue)
    n.waiters = set(e.waiters)
    n.origin_queue = deque(e.origin_queue)
    return n


def _copy_vehicle(v: "Vehicle") -> "Vehicle":
    n = copy.copy(v)  # la ruta no se modifica nunca: se comparte
    n.edge_log = list(v.edge_log)
    n.waits = list(v.waits)
    return n


@dataclass
class Vehicle:
    id: str
    route: list[str]
    t_spawn: float
    special: str | None = None  # None | "ambulancia" | "bomberos"
    idx: int = 0
    t_enter: float | None = None  # entró al primer arco
    t_end: float | None = None
    t_stopline: float = 0.0  # llegada a la línea de detención del arco actual
    t_edge_enter: float = 0.0  # entrada al arco actual
    queued: bool = False  # está detenido en la cola del arco actual
    units: int = 1  # espacio que ocupa (auto/ambulancia = 1, bomberos = 2)
    priority: bool = False  # pide prioridad semafórica (estrategia `prioridad`)
    blocked_since: float | None = None  # inicio del bloqueo por spillback como cabeza de fila
    at_origin: bool = False  # esperando fuera de la red porque el arco de origen está lleno
    edge_log: list[tuple[str, float, float]] = field(default_factory=list)  # (arco, t_entrada, t_salida)
    stops: int = 0
    waits: list[tuple[str, float]] = field(default_factory=list)  # (nodo, espera_s)


class Simulation:
    def __init__(self, edges: list[Edge], signals: dict[str, Signal] | None = None,
                 stops: set[str] | None = None, give_ways: set[str] | None = None,
                 minor_edges: set[str] | None = None, seed: int = 0) -> None:
        self.edges: dict[str, Edge] = {e.id: e for e in edges}
        self.signals: dict[str, Signal] = signals or {}
        self.stops: set[str] = stops or set()  # nodos con pare
        self.give_ways: set[str] = give_ways or set()  # nodos con ceda el paso
        self.minor_edges: set[str] | None = minor_edges  # accesos secundarios (donde aplica pare/ceda)
        self._incoming: dict[str, list[str]] = {}
        for e in edges:
            self._incoming.setdefault(e.v, []).append(e.id)
        self.t = 0.0
        self.rng = random.Random(seed)
        self.vehicles: dict[str, Vehicle] = {}
        self.completed: list[str] = []
        self._events: list[tuple[float, int, str, tuple]] = []
        self._seq = 0
        self._next_vid = 0
        # prioridad semafórica activa: nodo -> (arco con verde forzado, inicio del verde, id del vehículo)
        self.preempt: dict[str, tuple[str, float, str]] = {}
        self._preempt_waiters: dict[str, set[str]] = {}
        self.preempt_log: list[tuple[str, float, float]] = []  # (nodo, inicio, fin) para métricas
        # anti-bloqueo circular (como el teleport de SUMO): None lo desactiva
        self.gridlock_release_s: float | None = GRIDLOCK_RELEASE_S
        self.gridlock_releases: list[tuple[float, str, str]] = []  # (t, arco, vehículo) entradas forzadas
        # purga de vehículos terminados (simulación en vivo): None = se guardan todos
        self.purge_completed_s: float | None = None
        self.n_purged = 0  # viajes terminados que ya se borraron de `vehicles`
        self.purged_tt_sum = 0.0  # suma de sus tiempos de viaje (para promedios)

    # ---------- API pública ----------
    # atributos que nunca cambian durante la simulación: se comparten entre copias
    _SHARED = frozenset({"stops", "give_ways", "minor_edges", "_incoming"})

    def copy(self) -> "Simulation":
        """Copia independiente para comparar estrategias con el mismo tráfico (decisión 0010).

        Equivale a `copy.deepcopy`, pero más rápida: comparte lo que no cambia (vehículos que ya
        terminaron, semáforos, rutas, estructura de la red) y copia solo el estado mutable.
        Cualquier atributo nuevo que no esté contemplado aquí se copia con deepcopy (seguro por defecto).
        """
        new = object.__new__(type(self))
        nd = new.__dict__
        for k, v in self.__dict__.items():
            if k in self._SHARED or v is None or isinstance(v, (bool, int, float, str)):
                nd[k] = v
            elif k == "edges":
                nd[k] = {eid: _copy_edge(e) for eid, e in v.items()}
            elif k == "vehicles":
                nd[k] = {vid: (x if x.t_end is not None else _copy_vehicle(x)) for vid, x in v.items()}
            elif k in ("signals", "preempt"):  # valores inmutables (Signal no se modifica; tuplas)
                nd[k] = dict(v)
            elif k in ("_events", "completed", "preempt_log", "gridlock_releases"):  # listas de inmutables
                nd[k] = list(v)
            elif k == "_preempt_waiters":
                nd[k] = {n: set(w) for n, w in v.items()}
            else:  # rng y cualquier atributo futuro
                nd[k] = copy.deepcopy(v)
        return new

    def add_vehicle(self, route: list[str], t: float | None = None, special: str | None = None,
                    vid: str | None = None, units: int = 1, priority: bool = False) -> str:
        self._validate_route(route)
        vid = vid or f"v{self._next_vid}"
        self._next_vid += 1
        t = self.t if t is None else t
        self.vehicles[vid] = Vehicle(vid, list(route), t, special, units=units, priority=priority)
        self._push(t, "spawn", (vid,))
        return vid

    def run(self, until: float) -> None:
        while self._events and self._events[0][0] <= until + EPS:
            t, _, kind, args = heapq.heappop(self._events)
            self.t = t
            getattr(self, f"_on_{kind}")(*args)
        self.t = max(self.t, until)
        if self.purge_completed_s is not None:
            self._purge(self.t - self.purge_completed_s)

    def _purge(self, cutoff: float) -> None:
        """Borra de `vehicles` los viajes terminados antes de `cutoff` (guarda conteo y tiempo total).
        `completed` está en orden de llegada, así que basta con recortar desde el inicio."""
        k = 0
        for vid in self.completed:
            veh = self.vehicles[vid]
            if veh.t_end >= cutoff:
                break
            self.n_purged += 1
            self.purged_tt_sum += veh.t_end - veh.t_spawn
            del self.vehicles[vid]
            k += 1
        if k:
            del self.completed[:k]

    def edge_state(self) -> list[dict]:
        """Ocupación por arco = autos en la fila / capacidad (decisión 0005)."""
        return [{"edge_id": e.id, "occupancy": round(len(e.queue) / e.storage, 3), "queue": len(e.queue),
                 "count": e.count} for e in self.edges.values()]

    def pending(self) -> list[str]:
        return [v for v, veh in self.vehicles.items() if veh.t_end is None]

    def trip_metrics(self, vid: str) -> dict:
        veh = self.vehicles[vid]
        t_free = sum(self.edges[e].free_time_s for e in veh.route)
        t_real = None if veh.t_end is None else veh.t_end - veh.t_spawn
        return {"t_free_s": round(t_free, 1), "t_real_s": None if t_real is None else round(t_real, 1),
                "delay_s": None if t_real is None else round(t_real - t_free, 1), "stops": veh.stops,
                "waits": [{"node_id": n, "wait_s": round(w, 1)} for n, w in veh.waits]}

    # ---------- eventos ----------
    def _push(self, t: float, kind: str, args: tuple) -> None:
        heapq.heappush(self._events, (t, self._seq, kind, args))
        self._seq += 1

    def _on_spawn(self, vid: str) -> None:
        veh = self.vehicles[vid]
        if veh.t_enter is not None:  # evento repetido de un vehículo que ya entró
            return
        first = self.edges[veh.route[0]]
        oq = first.origin_queue
        if not self._has_room(first, veh) or (oq and oq[0] != vid):
            # arco de origen lleno (o hay otros esperando antes): espera fuera de la red, en orden de llegada,
            # hasta que `_wake(first)` avise que se liberó espacio (sin reintentos periódicos)
            if not veh.at_origin:
                veh.at_origin = True
                oq.append(vid)
            return
        if oq and oq[0] == vid:
            oq.popleft()
            veh.at_origin = False
        first.count += veh.units
        veh.t_enter = self.t
        veh.t_edge_enter = self.t
        self._push(self.t + first.free_time_s, "arrive", (first.id, vid))
        self._maybe_preempt(veh, first)
        if oq:  # puede que quepa el siguiente que espera
            self._push(self.t, "spawn", (oq[0],))

    def _on_arrive(self, eid: str, vid: str) -> None:
        edge, veh = self.edges[eid], self.vehicles[vid]
        if veh.idx == len(veh.route) - 1:  # fin del viaje: sale de la red al final del último arco
            edge.count -= veh.units
            veh.edge_log.append((eid, veh.t_edge_enter, self.t))
            veh.t_end = self.t
            self.completed.append(vid)
            self._wake(edge)
            return
        veh.t_stopline = self.t
        veh.queued = True
        edge.queue.append(vid)
        if len(edge.queue) == 1:
            self._push(max(self.t, edge.next_free_t), "try", (eid,))

    def _on_try(self, eid: str) -> None:
        edge = self.edges[eid]
        if not edge.queue:
            return
        if self.t + EPS < edge.next_free_t:
            self._push(edge.next_free_t, "try", (eid,))
            return
        veh = self.vehicles[edge.queue[0]]
        nxt = self.edges[veh.route[veh.idx + 1]]
        mov = (edge.id, nxt.id)
        # el plazo anti-bloqueo cuenta tiempo continuo SIN espacio aguas abajo: si hay espacio, se reinicia
        # (aunque la cabeza no pueda cruzar ahora por un rojo, un pare, un ceda el paso o una prioridad)
        if veh.blocked_since is not None and self._has_room(nxt, veh):
            veh.blocked_since = None

        sig = self.signals.get(edge.v)
        pre = self.preempt.get(edge.v)
        if pre is not None:
            p_edge, p_start, _ = pre
            if eid != p_edge:  # otro acceso: rojo mientras dure la prioridad
                self._preempt_waiters.setdefault(edge.v, set()).add(eid)
                return
            if self.t + EPS < p_start:  # acceso de la emergencia: verde tras el despeje
                self._push(p_start, "try", (eid,))
                return
        elif sig is not None and not sig.allows(mov, self.t):
            tg = sig.next_green(mov, self.t)
            if tg is None:
                raise ValueError(f"El movimiento {mov} nunca tiene verde en el semáforo {edge.v}")
            self._push(tg, "try", (eid,))
            return
        is_minor = self.minor_edges is None or eid in self.minor_edges
        if edge.v in self.stops and is_minor and self.t + EPS < veh.t_stopline + STOP_MIN_S:
            self._push(veh.t_stopline + STOP_MIN_S, "try", (eid,))
            return
        if edge.v in self.give_ways and self.minor_edges is not None and eid in self.minor_edges:
            majors = [m for m in self._incoming.get(edge.v, []) if m not in self.minor_edges]
            if any(self.edges[m].queue for m in majors):  # la calle prioritaria tiene fila
                self._push(self.t + GIVE_WAY_RETRY_S, "try", (eid,))
                return
        if not self._has_room(nxt, veh):  # spillback: espera aunque tenga verde
            limit = self.gridlock_release_s
            if veh.blocked_since is None:
                veh.blocked_since = self.t
                if limit is not None:  # revisar de nuevo cuando venza el plazo, por si es un ciclo (1 evento por bloqueo)
                    self._push(self.t + limit, "try", (eid,))
            if limit is None or self.t + EPS < veh.blocked_since + limit:
                nxt.waiters.add(eid)
                return
            # bloqueo demasiado largo (probable ciclo de arcos llenos): entra aunque exceda la capacidad
            self.gridlock_releases.append((self.t, nxt.id, veh.id))
        veh.blocked_since = None

        # descarga
        edge.queue.popleft()
        edge.count -= veh.units
        veh.edge_log.append((eid, veh.t_edge_enter, self.t))
        edge.next_free_t = self.t + edge.headway_s
        wait = self.t - veh.t_stopline
        if wait > 0.5:
            veh.stops += 1
            veh.waits.append((edge.v, wait))
        nxt.count += veh.units
        veh.idx += 1
        veh.queued = False
        veh.t_edge_enter = self.t
        self._push(self.t + nxt.free_time_s, "arrive", (nxt.id, veh.id))
        if veh.priority and self.preempt.get(edge.v, (None, 0, None))[2] == veh.id:
            self._release_preempt(edge.v)
        self._maybe_preempt(veh, nxt)
        self._wake(edge)
        if edge.queue:
            self._push(edge.next_free_t, "try", (eid,))

    def _maybe_preempt(self, veh: Vehicle, edge: Edge) -> None:
        """La emergencia entró a `edge`: si al final hay semáforo, se le da verde a su acceso."""
        if not veh.priority or veh.idx >= len(veh.route) - 1:
            return
        node = edge.v
        sig = self.signals.get(node)
        if sig is None or node in self.preempt:
            return
        mov = (edge.id, veh.route[veh.idx + 1])
        start = self.t if sig.allows(mov, self.t) else self.t + PREEMPT_CLEAR_S
        self.preempt[node] = (edge.id, start, veh.id)
        if edge.queue:  # la fila delante de la emergencia también avanza
            self._push(max(start, edge.next_free_t), "try", (edge.id,))

    def _release_preempt(self, node: str) -> None:
        """La emergencia cruzó: el semáforo vuelve a su programación normal."""
        _, start, _ = self.preempt.pop(node)
        self.preempt_log.append((node, start, self.t))
        for w in sorted(self._preempt_waiters.pop(node, set())):
            self._push(self.t, "try", (w,))

    @staticmethod
    def _has_room(edge: Edge, veh: Vehicle) -> bool:
        # un vehículo largo siempre cabe en un arco vacío (aunque sea más corto que él)
        return edge.count == 0 or edge.count + veh.units <= edge.storage

    def _wake(self, edge: Edge) -> None:
        """Se liberó un espacio en `edge`: despierta a los arcos aguas arriba bloqueados."""
        for w in sorted(edge.waiters):
            self._push(self.t, "try", (w,))
        edge.waiters.clear()
        if edge.origin_queue:  # y a los vehículos que esperan entrar a la red por este arco
            self._push(self.t, "spawn", (edge.origin_queue[0],))

    def _validate_route(self, route: list[str]) -> None:
        for a, b in zip(route, route[1:]):
            if self.edges[a].v != self.edges[b].u:
                raise ValueError(f"Ruta no conectada: {a} -> {b}")
