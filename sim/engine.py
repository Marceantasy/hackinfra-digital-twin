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

Dosificación móvil (`add_vehicle(..., dose=(k, r))` o `(k, r, f0, lam)`): una "ambulancia futura" va `k` cruces por
delante en la ruta. Desde ese cruce se expande un BFS de `r` cruces aguas arriba y, en los semáforos
alcanzados, al movimiento que lleva hacia la ruta se le quita una fracción `f0 · e^(−d/lam)` de su
verde (`d` = profundidad del BFS). Se levanta cuando la emergencia real pasa. Un corte total (f = 1)
además vence a los `DOSE_MAX_S`.
Compensación (`dose_compensation`): al liberarse, el acceso afectado alarga cada verde en `f × verde`
durante lo mismo que estuvo restringido (tope `DOSE_COMP_MAX_S`); los otros accesos esperan.

Vaciado (`add_vehicle(..., flush=(k, w))`): en los `k` semáforos por delante, el acceso de la propia ruta
alarga cada verde en `w × verde` hasta que la emergencia cruza, para sacar la fila antes de que llegue.
Después los otros accesos de ese cruce recuperan el tiempo (si `dose_compensation`). Ninguna extensión
deja a la fase que sigue con menos de `MIN_GREEN_S`.

Vaciado adaptativo (`add_vehicle(..., adapt=margen_s)`, decisión 0020): para cada semáforo de la ruta se calcula
`t_set = ETA − fila × headway − margen − despeje` y solo entonces se fuerza el verde del acceso (como la prioridad):
si el verde natural ya cubre la llegada, no se corta a nadie; si llega en rojo, el verde se adelanta (la fase en
curso conserva `MIN_GREEN_S`); una fila larga lo adelanta más. Vence a los `ADAPT_MAX_S` si no logra pasar.

Pare y ceda el paso aplican solo a los accesos secundarios (`minor_edges`); si no se entrega
esa información, el pare aplica a todos los accesos y el ceda el paso no exige nada.
Grafo desde network.geojson: `sim/network.py`. Demanda: `sim/demand.py`. Frames: `sim/frames.py`.
"""
from __future__ import annotations

import copy
import heapq
import math
import random
from collections import deque
from dataclasses import dataclass, field

VEH_LEN_M = 7.0
SAT_HEADWAY_S = 2.0  # por pista
STOP_MIN_S = 2.0
GIVE_WAY_RETRY_S = 1.0
PREEMPT_CLEAR_S = 4.0  # amarillo + todo rojo antes de dar verde a la emergencia
# Decisión 0027: la emergencia que tiene la prioridad del cruce pasa al frente de la fila de su acceso (los autos se abren).
# Sin esto, una ambulancia con verde a su favor espera a que salgan los autos de adelante (FIFO). Apagar para reproducir lo anterior.
EMERGENCY_OVERTAKES_QUEUE = True
# G4 (0022, revisión): cuánto antes debe llegar quien pide para quitarle el cruce a la dueña. Con `PREEMPT_CLEAR_S` (4 s, lo anterior) la
# que pedía primero se quedaba el cruce aunque la otra llegara antes por menos de 4 s, y la perdida era la que llegaba antes.
PRIO_STEAL_MARGIN_S = 0.5  # SUPUESTO: solo evita oscilar en empates
# Decisión 0028: una emergencia con `red_run` (estrategia `base_rojo`) no espera el verde: tras `red_run` s en la línea de detención
# cruza en rojo (sirena, baja velocidad) y pasa al frente de la fila. No fuerza el verde ni detiene al resto: solo la pausa propia.
YIELD_HOLD_MAX_S = 30.0  # SUPUESTO (0027): el verde forzado se sostiene como mucho esto para que salgan los autos que la emergencia adelantó
# SUPUESTO: sin fuente; SUMO usa 300 s (time-to-teleport). 120 s rompe los ciclos sin alterar el flujo normal.
GRIDLOCK_RELEASE_S = 120.0  # sin espacio aguas abajo por más de esto ⇒ se fuerza la entrada (anti-bloqueo circular)
DOSE_MAX_S = 90.0  # SUPUESTO: duración máxima de un corte total (una vez por emergencia y movimiento)
DOSE_F0 = 0.8  # SUPUESTO: fracción del verde que se quita en el cruce de la ambulancia futura (d = 0)
DOSE_LAMBDA = 2.0  # SUPUESTO: escala del decaimiento exponencial, en cruces
DOSE_COMP_MAX_S = 120.0  # SUPUESTO: duración máxima de la compensación
FLUSH_MAX_S = 120.0  # SUPUESTO: duración máxima del vaciado en un cruce
ADAPT_MAX_S = 60.0  # SUPUESTO: un verde forzado que no logra pasar a la emergencia (spillback) se suelta tras esto
ADAPT_LATE_S = 30.0  # SUPUESTO (B2): el verde forzado se mantiene hasta la ETA + esto si la emergencia llega tarde
ADAPT_ON_ARRIVAL = True  # B2: si llega a la línea sin verde forzado (llegó antes de lo previsto), pide prioridad al llegar
ADAPT_UNCERT = 0.05  # SUPUESTO (E1): margen extra por cada segundo que falta para llegar (la ETA lejana es más incierta)
ADAPT_REARM = True  # E1: el verde anticipado se recalcula al entrar a cada cuadra y al llegar a la línea
ADAPT_PROGRESS = False  # E2: el verde forzado se sostiene mientras la emergencia avance y se suelta si se estanca (probado: sin ganancia clara)
ADAPT_CHECK_S = 10.0  # SUPUESTO: cada cuánto se revisa si la emergencia avanza
ADAPT_STALL_S = 30.0  # SUPUESTO: sin avanzar durante esto ⇒ se suelta el verde (spillback real, no una fila que anda lento)
ADAPT_CAP_S = 300.0  # SUPUESTO: tope absoluto de un verde forzado, para no dejar a las transversales sin servicio
ADAPT_COOLDOWN_S = 30.0  # SUPUESTO: espera antes de volver a forzarlo
SPILL_S = 5.0  # SUPUESTO (E4): cada cuánto se revisa si hay arcos llenos por delante en la ruta (0024: intensidad `intenso`)
SPILL_K = 8  # SUPUESTO (E4): cuántos arcos por delante se revisan
SPILL_FILL = 0.6  # SUPUESTO (E4): un arco cuenta como lleno si ocupa al menos esta fracción de su capacidad (1 = sin espacio)
SPILL_HOLD_S = 120.0  # SUPUESTO (E4): cuánto dura un verde propagado sin `adapt` (con `adapt`, ADAPT_MAX_S)
SPILL_COOLDOWN_S = 10.0  # SUPUESTO (E4): espera entre dos verdes propagados al mismo cruce (no dejar sin verde a las transversales)
REPLAN_S = 30.0  # SUPUESTO (E4): cada cuánto se recalcula la ruta mientras la emergencia espera en una fila
MIN_GREEN_S = 7.0  # SUPUESTO: verde que siempre se respeta a la fase que sigue a una extensión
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

    def phase_elapsed(self, t: float) -> float:
        """Segundos que lleva la fase en curso en `t` (0 si es todo rojo)."""
        x = (t - self.offset_s + EPS) % self.cycle_s
        acc = 0.0
        for g, _ in self.phases:
            if x < acc + g:
                return x - acc
            acc += g
        return 0.0

    def allows(self, mov: Movement, t: float) -> bool:
        i = self.phase_at(t)
        return i is not None and self._in_phase(mov, i)

    def green_window(self, mov: Movement, t: float) -> tuple[float, float] | None:
        """(inicio, fin) de la fase en curso en `t` si da verde a `mov`."""
        i = self.phase_at(t)
        if i is None or not self._in_phase(mov, i):
            return None
        x = (t - self.offset_s + EPS) % self.cycle_s
        start = t + EPS - x + sum(g for g, _ in self.phases[:i])
        return start, start + self.phases[i][0]

    def extension_limits(self, eid: str, i: int) -> tuple[float, float]:
        """Para el verde de `eid` que termina en la fase `i`: (alargue máximo, despeje que le sigue).
        El alargue lo paga entero la fase siguiente, que conserva al menos `MIN_GREEN_S`; el todo rojo se
        corre, no se usa."""
        clearance, n = 0.0, len(self.phases)
        for step in range(1, n):
            j = (i + step) % n
            g, movs = self.phases[j]
            if eid in self._in_edges[j]:
                break
            if movs:
                return max(0.0, g - MIN_GREEN_S), clearance
            clearance += g
        return 0.0, 0.0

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
    red_run: float | None = None  # 0028: pausa (s) en la línea de detención antes de cruzar en rojo; None = respeta el rojo
    dose: tuple | None = None  # (k, r[, f0, lam]) de la dosificación móvil
    dose_upto: int = -1  # último índice de la ruta por el que ya pasó la ambulancia futura
    flush: tuple[int, float] | None = None  # (k, w) del vaciado
    flush_upto: int = -1
    adapt: float | None = None  # margen (s) del vaciado adaptativo: verde forzado según la fila de cada cruce
    adapt_gen: int = 0  # generación de los eventos `adapt`: al recalcular, los de la anterior se descartan
    replan: object | None = None  # (sim, vehículo) -> cola nueva de la ruta o None (E4); lo entrega la capa de ruteo
    replan_s: float = REPLAN_S
    n_replans: int = 0  # veces que cambió la ruta en el camino
    spill: bool = False  # E4: propaga el verde al final de los arcos llenos de la ruta (spillback)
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
        self._yielded: dict[str, list[str]] = {}  # 0027: emergencia -> autos de la fila que adelantó
        # emergencias que esperan la prioridad de un cruce ocupado por otra (decisión 0022): nodo -> [(id, índice en la ruta)]
        self._prio_wait: dict[str, list[tuple[str, int]]] = {}
        self.preempt_log: list[tuple[str, float, float]] = []  # (nodo, inicio, fin) para métricas
        # error del estimador de ETA que usa el verde anticipado (s): ETA estimada − ETA real. Negativo = estima la llegada
        # antes de lo real (la emergencia llega tarde). 0 en operación; sirve para medir la tolerancia (Fase 4b, B2)
        self.eta_error_s = 0.0
        self.eta_error_rel = 0.0  # ídem, proporcional al tiempo que falta: ETA estimada = real + rel × (real − ahora)
        # E2: (vehículo, cruce) -> (posición vista en la última revisión, instante en que avanzó por última vez)
        self._adapt_prog: dict[tuple[str, int], tuple[tuple, float]] = {}
        self._spill_last: dict[tuple[str, str], float] = {}  # (vehículo, cruce) -> último verde propagado
        self.spill_log: list[tuple[float, str]] = []  # (t, cruce) para métricas
        # dosificación: movimiento -> (id del vehículo, índice de la ruta que lo libera, fracción de verde quitada, inicio)
        self.dosed: dict[Movement, tuple[str, int, float, float]] = {}
        self._dose_waiters: dict[Movement, set[str]] = {}
        self._dose_spent: set[tuple[str, Movement]] = set()  # ya agotaron DOSE_MAX_S: no se vuelven a cortar
        self.dose_log: list[tuple[float, Movement]] = []  # (inicio, movimiento) para métricas
        self.dose_compensation = False  # la compensación posterior duplicó el atasco en punta calibrada (research/vaciado.md)
        self.flushed: dict[str, tuple[str, str, int, float]] = {}  # nodo -> (id, acceso, índice, inicio)
        self.flush_log: list[tuple[float, str]] = []  # (inicio, nodo) para métricas
        self.comp: dict[str, dict[str, tuple[float, float]]] = {}  # nodo -> acceso -> (fracción extra, hasta)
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
            elif k == "_prio_wait":
                nd[k] = {n: list(w) for n, w in v.items()}
            else:  # rng y cualquier atributo futuro
                nd[k] = copy.deepcopy(v)
        return new

    def add_vehicle(self, route: list[str], t: float | None = None, special: str | None = None,
                    vid: str | None = None, units: int = 1, priority: bool = False,
                    dose: tuple | None = None, flush: tuple[int, float] | None = None,
                    adapt: float | None = None, replan: object | None = None, lead_s: float = 0.0,
                    spill: bool = False, red_run: float | None = None) -> str:
        """`lead_s` (E4): el aviso llega `lead_s` antes de la salida: el verde anticipado se programa desde el aviso
        con la ETA de la salida (`t` es la salida, no el aviso)."""
        self._validate_route(route)
        vid = vid or f"v{self._next_vid}"
        self._next_vid += 1
        t = self.t if t is None else t
        self.vehicles[vid] = Vehicle(vid, list(route), t, special, units=units, priority=priority, dose=dose, flush=flush,
                                    adapt=adapt, replan=replan, spill=spill, red_run=red_run)
        self._push(t, "spawn", (vid,))
        if adapt is not None and lead_s > 0:
            self._push(t - lead_s, "dispatch", (vid,))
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

    def _on_dispatch(self, vid: str) -> None:
        """E4: llegó el aviso, la emergencia aún no sale: se programa el verde anticipado de su ruta."""
        veh = self.vehicles[vid]
        if veh.t_enter is None:
            self._arm_adaptive(veh)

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
        self._update_dosing(veh)
        self._update_flush(veh)
        self._arm_adaptive(veh)
        if veh.spill:
            self._push(self.t, "spill", (vid,))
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
            if veh.dose:
                self._release_dosing(vid, veh.idx + 1)
            if veh.flush:
                self._release_flush(vid, veh.idx + 1)
            self._wake(edge)
            return
        veh.t_stopline = self.t
        veh.queued = True
        edge.queue.append(vid)
        if veh.replan is not None:
            self._replan(veh)
            self._push(self.t + veh.replan_s, "replan", (vid, veh.idx))
        if ADAPT_REARM and veh.adapt is not None:
            self._arm_adaptive(veh)  # llegó a la línea: ahora se conoce la fila que tiene delante
        if ADAPT_ON_ARRIVAL and veh.adapt is not None and veh.priority and edge.v in self.signals:
            # llegó en rojo y sin verde anticipado (antes de lo previsto): prioridad normal, sin cortar un verde natural
            if not self.signals[edge.v].allows((eid, veh.route[veh.idx + 1]), self.t):
                self._request_priority(veh, veh.idx)
        cur = self.preempt.get(edge.v)
        if cur is not None and cur[2] == vid and cur[0] == eid:  # llega con el verde ya concedido a su nombre
            self._promote(veh, eid)
        elif veh.red_run is not None:  # 0028: los autos se abren; cruza en rojo tras su pausa
            self._promote(veh, eid)
        if len(edge.queue) == 1:
            self._push(max(self.t, edge.next_free_t), "try", (eid,))

    # ---------- verde propagado contra el spillback (E4) ----------
    def _on_spill(self, vid: str) -> None:
        """Si un arco de la ruta por delante está lleno, la fila no puede avanzar aunque haya verde: se fuerza el verde
        al final de ese arco (si el siguiente también está lleno, al suyo) para que se vacíe y deje espacio."""
        veh = self.vehicles.get(vid)
        if veh is None or veh.t_end is not None:
            return
        self._push(self.t + SPILL_S, "spill", (vid,))
        last = min(veh.idx + SPILL_K, len(veh.route) - 2)
        for j in range(veh.idx + 1, last + 1):
            edge = self.edges[veh.route[j]]
            if edge.v not in self.signals or edge.count == 0 or edge.count + veh.units <= SPILL_FILL * edge.storage:
                continue  # sin semáforo, vacío, o con espacio (SPILL_FILL = 1: lo mismo que `_has_room`)
            key = (vid, edge.v)
            if self.preempt.get(edge.v, (None, 0, None))[2] == vid or \
                    self.t - self._spill_last.get(key, -1e9) < SPILL_HOLD_S + SPILL_COOLDOWN_S:
                continue
            if self._request_priority(veh, j):
                self._spill_last[key] = self.t
                self.spill_log.append((self.t, edge.v))
                cur = self.preempt.get(edge.v)
                if veh.adapt is None and cur is not None and cur[2] == vid:  # sin `adapt` nadie lo suelta: vence solo
                    self._push(self.t + SPILL_HOLD_S, "adapt_expire", (vid, j, cur[1]))

    # ---------- replanificación en el camino (E4) ----------
    def _on_replan(self, vid: str, idx: int) -> None:
        veh = self.vehicles.get(vid)
        if veh is None or veh.t_end is not None or veh.idx != idx or not veh.queued:
            return  # ya cruzó esa línea: el próximo arribo programa su propia revisión
        self._replan(veh)
        self._push(self.t + veh.replan_s, "replan", (vid, idx))

    def _replan(self, veh: Vehicle) -> None:
        """Pide una cola nueva para la ruta (después del arco actual) y la cambia si hay una mejor. Las concesiones
        de prioridad de cruces que dejan de estar en la ruta se sueltan."""
        tail = veh.replan(self, veh) if veh.replan is not None else None
        if not tail or tail == veh.route[veh.idx + 1:]:
            return
        old = veh.route[veh.idx + 1:]
        veh.route = veh.route[:veh.idx + 1] + list(tail)  # lista nueva: la antigua se comparte con las copias
        veh.n_replans += 1
        for e in old:  # cruces que ya no recorre: se suelta el verde forzado a su nombre
            node = self.edges[e].v
            if e not in veh.route[veh.idx + 1:] and self.preempt.get(node, (None, 0, None))[2] == veh.id:
                self._release_preempt(node)
        veh.blocked_since = None  # el bloqueo era del arco anterior
        cur = self.edges[veh.route[veh.idx]]
        if cur.queue and cur.queue[0] == veh.id:  # estaba esperando espacio aguas abajo: reintenta con el arco nuevo
            self._push(self.t, "try", (cur.id,))
        self._arm_adaptive(veh)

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
        extended, hold = self._extensions(edge.v) if pre is None and edge.v in self.comp else ({}, None)
        # el alargue solo deja pasar los movimientos que tienen verde en la fase alargada (no todo el acceso)
        ext_ok = any(sig._in_phase(mov, i) for i in extended.get(eid, ()))
        if hold is not None and not ext_ok:  # otro acceso (u otro movimiento) tiene el verde alargado, o hay despeje
            self._push(hold, "try", (eid,))
            return
        if pre is not None:
            p_edge, p_start, _ = pre
            if eid != p_edge:  # otro acceso: rojo mientras dure la prioridad
                self._preempt_waiters.setdefault(edge.v, set()).add(eid)
                return
            if self.t + EPS < p_start:  # acceso de la emergencia: verde tras el despeje
                self._push(p_start, "try", (eid,))
                return
        elif sig is not None and not ext_ok and not sig.allows(mov, self.t):
            tg = sig.next_green(mov, self.t)
            if tg is None:
                raise ValueError(f"El movimiento {mov} nunca tiene verde en el semáforo {edge.v}")
            if veh.red_run is not None:  # 0028: cruza en rojo tras la pausa, o antes si llega el verde
                t_go = veh.t_stopline + veh.red_run
                if self.t + EPS < t_go:
                    self._push(min(tg, t_go), "try", (eid,))
                    return
            else:
                self._push(tg, "try", (eid,))
                return
        if pre is None and mov in self.dosed:  # entrada hacia la ruta de una emergencia que viene
            factor = self.dosed[mov][2]
            if factor >= 1:
                self._dose_waiters.setdefault(mov, set()).add(eid)
                return
            window = sig.green_window(mov, self.t)  # solo se usa la primera parte de cada verde
            if window and self.t + EPS >= window[0] + (window[1] - window[0]) * (1 - factor):
                tg = sig.next_green(mov, window[1] + 2 * EPS)
                self._push(max(tg, window[1] + 2 * EPS), "try", (eid,))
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
        if self.preempt.get(edge.v, (None, 0, None))[2] == veh.id and not self._hand_over_green(edge, veh):
            self._release_preempt(edge.v)
        self._update_dosing(veh)
        self._update_flush(veh)
        self._maybe_preempt(veh, nxt)
        if ADAPT_REARM and veh.adapt is not None:
            self._arm_adaptive(veh)  # entró a una cuadra nueva: la ETA y la fila cambiaron
        self._wake(edge)
        if edge.queue:
            self._push(edge.next_free_t, "try", (eid,))

    def _maybe_preempt(self, veh: Vehicle, edge: Edge) -> None:
        """La emergencia entró a `edge`: si al final hay semáforo, se le da verde a su acceso."""
        if not veh.priority or veh.adapt is not None or veh.idx >= len(veh.route) - 1:
            return  # con `adapt` el verde forzado lo decide `_on_adapt`, no la entrada al arco
        self._request_priority(veh, veh.idx)

    # ---------- varias emergencias en un cruce (decisión 0022) ----------
    def _eta_to(self, veh: Vehicle, j: int) -> float:
        """Llegada (cota inferior) de `veh` a la línea de detención del arco `j` de su ruta."""
        return self._adapt_eta(veh, j)

    def _prio_pos(self, veh: Vehicle, eid: str) -> int | None:
        """Índice (≥ idx) del arco `eid` en la ruta de `veh`, o None si ya lo cruzó."""
        for j in range(veh.idx, len(veh.route) - 1):
            if veh.route[j] == eid:
                return j
        return None

    def _promote(self, veh: Vehicle, eid: str) -> None:
        """Decisión 0027: `veh`, dueña de la prioridad del cruce al final de `eid`, pasa al frente de la fila de ese acceso,
        detrás de las emergencias que ya iban adelante (una no adelanta a otra: decisión 0022, A2)."""
        if not EMERGENCY_OVERTAKES_QUEUE or not (veh.priority or veh.red_run is not None) or not veh.queued \
                or veh.t_end is not None:
            return
        edge = self.edges[eid]
        q = edge.queue
        if veh.id not in q or veh.idx >= len(veh.route) or veh.route[veh.idx] != eid:
            return
        pos = list(q).index(veh.id)
        k = 0  # justo después de la última emergencia que va adelante: una no adelanta a otra
        for i in range(pos):
            if self.vehicles[q[i]].priority or self.vehicles[q[i]].red_run is not None:
                k = i + 1
        if k == pos:
            return  # ya va adelante (solo emergencias delante)
        if veh.priority:  # el traspaso del verde forzado (`_hand_over_green`) solo existe con prioridad
            self._yielded.setdefault(veh.id, []).extend(q[i] for i in range(k, pos))
        q.remove(veh.id)
        q.insert(k, veh.id)
        self._push(max(self.t, edge.next_free_t), "try", (eid,))

    def _hand_over_green(self, edge: Edge, veh: Vehicle) -> bool:
        """0027: la emergencia cruzó, pero los autos que adelantó siguen en la fila de este acceso: el verde forzado pasa a
        nombre del último de ellos (se suelta cuando cruza, o a los `YIELD_HOLD_MAX_S`) para que salgan igual que antes."""
        left = [c for c in self._yielded.pop(veh.id, []) if c in edge.queue]
        if not left:
            return False
        eid, start, _ = self.preempt[edge.v]
        self.preempt[edge.v] = (eid, start, left[-1])
        self._push(self.t + YIELD_HOLD_MAX_S, "yield_expire", (edge.v, left[-1], start))
        return True

    def _on_yield_expire(self, node: str, cid: str, start: float) -> None:
        cur = self.preempt.get(node)
        if cur is not None and cur[2] == cid and cur[1] == start:
            self._release_preempt(node)

    def _grant_priority(self, node: str, veh: Vehicle, j: int, start: float) -> None:
        edge = self.edges[veh.route[j]]
        self.preempt[node] = (edge.id, start, veh.id)
        self._promote(veh, edge.id)
        if veh.adapt is not None and ADAPT_PROGRESS:
            self._adapt_prog[(veh.id, j)] = (self._adapt_pos(veh), self.t)
            self._push(start + ADAPT_CHECK_S, "adapt_expire", (veh.id, j, start))  # revisión de progreso
        elif veh.adapt is not None:
            # dura ADAPT_MAX_S, o hasta ETA + ADAPT_LATE_S si es más (llega tarde pero sigue en camino)
            until = max(start + ADAPT_MAX_S, self._adapt_eta(veh, j) + ADAPT_LATE_S)
            self._push(until, "adapt_expire", (veh.id, j, start))
        if edge.queue:  # la fila delante de la emergencia también avanza
            self._push(max(start, edge.next_free_t), "try", (edge.id,))

    def _request_priority(self, veh: Vehicle, j: int) -> bool:
        """Pide la prioridad del cruce al final del arco `j`. Si lo tiene otra emergencia se atiende primero a la
        que llega antes (ETA); la otra queda en `_prio_wait` y la recibe al liberarse el cruce (+ despeje)."""
        edge = self.edges[veh.route[j]]
        node = edge.v
        sig = self.signals.get(node)
        if sig is None or j >= len(veh.route) - 1:
            return False
        cur = self.preempt.get(node)
        mov = (edge.id, veh.route[j + 1])
        if cur is None:
            self._grant_priority(node, veh, j, self.t if sig.allows(mov, self.t) else self.t + PREEMPT_CLEAR_S)
            return True
        if cur[2] == veh.id:
            return True
        holder = self.vehicles.get(cur[2])
        hj = self._prio_pos(holder, cur[0]) if holder is not None and holder.t_end is None else None
        if (hj is not None and cur[0] != edge.id
                and self._eta_to(veh, j) + PRIO_STEAL_MARGIN_S <= self._eta_to(holder, hj)):
            # llega antes que quien tiene el cruce: se lo quita y la otra pasa a esperar su turno
            self._prio_wait.setdefault(node, []).append((holder.id, hj))
            self._grant_priority(node, veh, j, self.t + PREEMPT_CLEAR_S if cur[1] <= self.t else
                                 (self.t if sig.allows(mov, self.t) else self.t + PREEMPT_CLEAR_S))
            return True
        waiting = self._prio_wait.setdefault(node, [])
        if (veh.id, j) not in waiting:
            waiting.append((veh.id, j))
        return False

    def _next_waiter(self, node: str) -> tuple[Vehicle, int] | None:
        """Quita de la espera a las que ya no corresponde y devuelve la de menor ETA (empate: la que pidió antes)."""
        best: tuple[float, int, Vehicle, int] | None = None
        keep = []
        for order, (vid, j) in enumerate(self._prio_wait.get(node, [])):
            veh = self.vehicles.get(vid)
            if veh is None or veh.t_end is not None or veh.idx > j:
                continue  # terminó o ya cruzó ese cruce
            keep.append((vid, j))
            key = (self._eta_to(veh, j), order)
            if best is None or key < best[:2]:
                best = (*key, veh, j)
        if keep:
            self._prio_wait[node] = keep
        else:
            self._prio_wait.pop(node, None)
        return (best[2], best[3]) if best else None

    def force_green(self, eid: str, next_eid: str, vid: str) -> bool:
        """Verde anticipado al acceso `eid` a nombre de la emergencia `vid` (lo pide un controlador externo, ver
        `sim/agent.py`). Mismo mecanismo y despeje que la prioridad; se suelta solo cuando `vid` cruza."""
        node = self.edges[eid].v
        sig = self.signals.get(node)
        if sig is None or node in self.preempt:
            return False
        start = self.t if sig.allows((eid, next_eid), self.t) else self.t + PREEMPT_CLEAR_S
        self.preempt[node] = (eid, start, vid)
        edge = self.edges[eid]
        if vid in self.vehicles:
            self._promote(self.vehicles[vid], eid)
        if edge.queue:
            self._push(max(start, edge.next_free_t), "try", (eid,))
        return True

    def release_green(self, node: str) -> None:
        if node in self.preempt:
            self._release_preempt(node)

    def _release_preempt(self, node: str) -> None:
        """La emergencia cruzó: el cruce pasa a la siguiente que espera, o vuelve a su programación normal."""
        eid, start, _ = self.preempt.pop(node)
        self.preempt_log.append((node, start, self.t))
        nxt = self._next_waiter(node)
        while nxt is not None:
            veh, j = nxt
            self._prio_wait[node].remove((veh.id, j))
            if not self._prio_wait[node]:
                del self._prio_wait[node]
            t_set = self._adapt_set_time(veh, j) if veh.adapt is not None else self.t
            if t_set > self.t + 0.5:  # con verde anticipado y aún lejos: vuelve a su hora, no se le da el cruce ahora
                self._push(t_set, "adapt", (veh.id, j, veh.adapt_gen))
                nxt = self._next_waiter(node)
                continue
            same = self.edges[veh.route[j]].id == eid  # mismo acceso: no hay que despejar
            self._grant_priority(node, veh, j, self.t if same else self.t + PREEMPT_CLEAR_S)
            return  # los autos de otros accesos siguen esperando: el cruce no volvió a su ciclo
        for w in sorted(self._preempt_waiters.pop(node, set())):
            self._push(self.t, "try", (w,))

    # ---------- vaciado adaptativo ----------
    def _adapt_eta(self, veh: Vehicle, j: int) -> float:
        """Cota inferior de la llegada de `veh` a la línea de detención del arco `j` (a velocidad libre)."""
        cur = self.edges[veh.route[veh.idx]]
        if veh.t_enter is None:  # E4: aún no sale (aviso anticipado): llega a la línea del primer arco tras salir
            eta = max(self.t, veh.t_spawn) + cur.free_time_s
        else:
            eta = self.t if veh.queued else max(self.t, veh.t_edge_enter + cur.free_time_s)
        for m in range(veh.idx + 1, j + 1):
            eta += self.edges[veh.route[m]].free_time_s
        return eta

    def _adapt_ahead(self, veh: Vehicle, j: int) -> int:
        """Unidades de vehículo que estarán delante de `veh` en la fila del arco `j`."""
        edge = self.edges[veh.route[j]]
        if j > veh.idx:
            return edge.count
        if not veh.queued:  # va por el arco: los autos que ya estaban llegan a la línea antes que ella
            return max(0, edge.count - veh.units)
        queue = list(edge.queue)
        ahead = queue[:queue.index(veh.id)] if veh.id in queue else queue
        return sum(self.vehicles[v].units for v in ahead)

    def _adapt_set_time(self, veh: Vehicle, j: int) -> float:
        edge = self.edges[veh.route[j]]
        drain = self._adapt_ahead(veh, j) * edge.headway_s  # lo que tarda en salir la fila de delante
        eta = self._adapt_eta(veh, j)
        remaining = max(0.0, eta - self.t)
        est = eta + self.eta_error_s + self.eta_error_rel * remaining
        margin = (veh.adapt or 0.0) + ADAPT_UNCERT * remaining  # más margen mientras más lejos esté el cruce
        return est - drain - margin - PREEMPT_CLEAR_S

    def _arm_adaptive(self, veh: Vehicle) -> None:
        """Agenda, por cada semáforo de la ruta, la revisión que decide cuándo forzar su verde. Cada llamada
        reemplaza a las anteriores (generación): se recalcula al cambiar la ETA o la fila."""
        if veh.adapt is None:
            return
        veh.adapt_gen += 1
        for j in range(veh.idx, len(veh.route) - 1):
            if self.edges[veh.route[j]].v in self.signals:
                self._push(max(self.t, self._adapt_set_time(veh, j)), "adapt", (veh.id, j, veh.adapt_gen))

    def _on_adapt(self, vid: str, j: int, gen: int) -> None:
        veh = self.vehicles.get(vid)
        if veh is None or veh.t_end is not None or veh.idx > j or gen != veh.adapt_gen:
            return
        edge = self.edges[veh.route[j]]
        node = edge.v
        if self.preempt.get(node, (None, 0, None))[2] == vid:
            return  # ya lo tiene
        t_set = self._adapt_set_time(veh, j)
        if t_set > self.t + 0.5:  # la emergencia va más lenta que a velocidad libre: se revisa más tarde
            self._push(t_set, "adapt", (vid, j, gen))
            return
        sig = self.signals[node]
        mov = (edge.id, veh.route[j + 1])
        if sig.allows(mov, self.t):
            window = sig.green_window(mov, self.t)
            eta = self._adapt_eta(veh, j)
            if window and window[1] >= eta + 1.0:  # el verde natural alcanza: no se corta a nadie
                self._push(max(self.t + 0.5, window[1] - 2.0), "adapt", (vid, j, gen))
                return
            start = self.t
        else:  # se adelanta el verde, pero la fase en curso conserva al menos MIN_GREEN_S
            start = self.t + max(PREEMPT_CLEAR_S, MIN_GREEN_S - sig.phase_elapsed(self.t))
        if node in self.preempt:  # lo tiene otra emergencia: se atiende por ETA (decisión 0022)
            self._request_priority(veh, j)
            return
        self._grant_priority(node, veh, j, start)

    def _adapt_pos(self, veh: Vehicle) -> tuple:
        """Posición de `veh` para saber si avanza: cuadra de la ruta y, si está en fila, cuántos tiene delante.
        Si va por la cuadra (aún no llegó a la línea) cuenta como avance continuo."""
        if not veh.queued:
            return (veh.idx, "mueve", self.t if not veh.at_origin else -1.0)
        return (veh.idx, "fila", self._adapt_ahead(veh, veh.idx))

    def _on_adapt_expire(self, vid: str, j: int, start: float) -> None:
        veh = self.vehicles.get(vid)
        node = self.edges[veh.route[j]].v if veh is not None else None
        cur = self.preempt.get(node, (None, None, None))
        if veh is None or veh.t_end is not None or veh.idx > j or cur[2] != vid or cur[1] != start:
            if veh is not None and cur[2] != vid:
                self._adapt_prog.pop((vid, j), None)
            return  # ya cruzó, lo tiene otra emergencia, o es el vencimiento de una concesión anterior
        if ADAPT_PROGRESS:
            pos, t_prog = self._adapt_prog.get((vid, j), (None, self.t))
            now = self._adapt_pos(veh)
            if now != pos:
                t_prog = self.t
                self._adapt_prog[(vid, j)] = (now, t_prog)
            if self.t - t_prog < ADAPT_STALL_S and self.t - start < ADAPT_CAP_S:  # avanza (o hace poco): se sostiene
                self._push(self.t + ADAPT_CHECK_S, "adapt_expire", (vid, j, start))
                return
            self._adapt_prog.pop((vid, j), None)
        self._release_preempt(node)
        if veh.adapt is not None:
            self._push(self.t + ADAPT_COOLDOWN_S, "adapt", (vid, j, veh.adapt_gen))

    # ---------- dosificación móvil ----------
    def _update_dosing(self, veh: Vehicle) -> None:
        """La emergencia avanzó: libera lo que ya pasó y mueve la ambulancia futura k cruces adelante."""
        if not veh.dose:
            return
        self._release_dosing(veh.id, veh.idx)
        k, r = veh.dose[:2]
        if k <= 0:
            return
        # el cruce i es el final de route[i]; el próximo de la emergencia es el índice veh.idx
        future = min(veh.idx + k - 1, len(veh.route) - 2)
        # recorre también los cruces intermedios (al salir, la ambulancia futura "pasa" por los primeros k)
        for i in range(max(veh.dose_upto + 1, veh.idx), future + 1):
            f0, lam = veh.dose[2:] or (DOSE_F0, DOSE_LAMBDA)
            self._dose_around(veh, i, r, f0, lam)
        veh.dose_upto = max(veh.dose_upto, future)

    def _dose_around(self, veh: Vehicle, i: int, r: int, f0: float, lam: float) -> None:
        """BFS de `r` cruces aguas arriba desde el cruce `i` de la ruta y corte de lo que va hacia la ruta."""
        center = self.edges[veh.route[i]].v
        route_pos = {self.edges[e].v: j for j, e in enumerate(veh.route[:-1])}  # cruce -> índice
        passed = {self.edges[e].v for e in veh.route[:veh.idx]}
        ahead = set(veh.route[veh.idx:])
        dist, frontier = {center: 0}, [center]
        for d in range(1, r + 1):
            nxt_frontier = []
            for n in frontier:
                for eid in self._incoming.get(n, []):
                    u = self.edges[eid].u
                    if u not in dist and u not in passed:
                        dist[u] = d
                        nxt_frontier.append(u)
            frontier = nxt_frontier
        outgoing: dict[str, list[str]] = {}
        for e in self.edges.values():
            if e.u in dist:
                outgoing.setdefault(e.u, []).append(e.id)
        for node, d in dist.items():
            if node not in self.signals or node in passed:
                continue  # solo se puede restringir donde hay semáforo
            release = route_pos.get(node, i)
            for a in self._incoming.get(node, []):
                if a in veh.route:  # nunca se frena la fila que va delante de la emergencia
                    continue
                for b in outgoing.get(node, []):
                    if self.edges[b].v == self.edges[a].u:
                        continue  # sin vuelta en U
                    toward = b in ahead or (node not in route_pos and dist.get(self.edges[b].v, d) < d)
                    if toward:
                        self._dose((a, b), veh.id, release, min(1.0, f0 * math.exp(-d / lam)))

    def _dose(self, mov: Movement, vid: str, release: int, factor: float) -> None:
        if (vid, mov) in self._dose_spent:
            return
        current = self.dosed.get(mov)
        if current is not None:
            if current[0] != vid:  # atiende a la primera, como la prioridad
                return
            release, factor, start = max(current[1], release), max(current[2], factor), current[3]
            was_full = current[2] >= 1
        else:
            start, was_full = self.t, False
            self.dose_log.append((self.t, mov))
        self.dosed[mov] = (vid, release, factor, start)
        if factor >= 1 and not was_full:
            self._push(self.t + DOSE_MAX_S, "dose_expire", (mov, vid))

    def _on_dose_expire(self, mov: Movement, vid: str) -> None:
        current = self.dosed.get(mov)
        if current is not None and current[0] == vid and current[2] >= 1:
            self._dose_spent.add((vid, mov))
            self._undose(mov)

    def _release_dosing(self, vid: str, idx: int) -> None:
        for mov, (owner, release, *_) in list(self.dosed.items()):
            if owner == vid and release < idx:
                self._undose(mov)

    def _undose(self, mov: Movement) -> None:
        _, _, factor, start = self.dosed.pop(mov)
        if self.dose_compensation and self.t > start:
            self._compensate(mov, factor, min(self.t - start, DOSE_COMP_MAX_S))
        for w in sorted(self._dose_waiters.pop(mov, set())):
            self._push(self.t, "try", (w,))

    def _compensate(self, mov: Movement, factor: float, duration: float) -> None:
        eid = mov[0]
        node = self.edges[eid].v
        old_factor, old_until = self.comp.setdefault(node, {}).get(eid, (0.0, 0.0))
        until = max(old_until, self.t + duration)
        self.comp[node][eid] = (max(old_factor, factor), until)
        sig = self.signals[node]  # despierta al acceso cuando termine su próximo verde
        base = self.t - ((self.t - sig.offset_s) % sig.cycle_s)
        for k in range(int(duration // sig.cycle_s) + 2):
            acc = 0.0
            for i, (g, _) in enumerate(sig.phases):
                acc += g
                end = base + k * sig.cycle_s + acc
                if eid in sig._in_edges[i] and self.t <= end < until:
                    self._push(end + EPS, "try", (eid,))

    def _extensions(self, node: str) -> tuple[dict[str, list[int]], float | None]:
        """Estado de las extensiones del cruce ahora: (accesos con verde alargado -> fases que se alargan,
        hasta cuándo esperan los demás, que incluye el despeje posterior)."""
        sig, active, hold = self.signals[node], {}, None
        x = (self.t - sig.offset_s + EPS) % sig.cycle_s
        for eid, (factor, until) in list(self.comp[node].items()):
            if self.t >= until:
                del self.comp[node][eid]
                continue
            now_phase = sig.phase_at(self.t)
            if now_phase is not None and eid in sig._in_edges[now_phase]:
                continue  # está en su verde normal
            acc = 0.0
            for i, (g, _) in enumerate(sig.phases):
                acc += g
                if eid not in sig._in_edges[i]:
                    continue
                since_end = (x - acc) % sig.cycle_s
                cap, clearance = sig.extension_limits(eid, i)
                length = min(factor * g, cap)
                # sin el margen de 1e-3 el redondeo reprograma en el mismo instante
                if length <= 0 or since_end >= length + clearance - 1e-3:
                    continue
                if since_end < length - 1e-3:
                    active.setdefault(eid, []).append(i)
                hold = max(hold or 0.0, self.t - since_end + length + clearance)
        return active, hold

    # ---------- vaciado de la ruta ----------
    def _update_flush(self, veh: Vehicle) -> None:
        if not veh.flush:
            return
        self._release_flush(veh.id, veh.idx)
        k, w = veh.flush
        if k <= 0:
            return
        last = min(veh.idx + k - 1, len(veh.route) - 2)
        for i in range(max(veh.flush_upto + 1, veh.idx), last + 1):
            eid = veh.route[i]
            node = self.edges[eid].v
            if node not in self.signals or node in self.flushed:
                continue
            self.flushed[node] = (veh.id, eid, i, self.t)
            self.flush_log.append((self.t, node))
            self._compensate((eid, veh.route[i + 1]), w, FLUSH_MAX_S)  # extiende el verde de la ruta
        veh.flush_upto = max(veh.flush_upto, last)

    def _release_flush(self, vid: str, idx: int) -> None:
        for node, (owner, eid, i, start) in list(self.flushed.items()):
            if owner != vid or i >= idx:
                continue
            del self.flushed[node]
            factor, _ = self.comp.get(node, {}).pop(eid, (0.0, 0.0))
            duration = min(self.t - start, DOSE_COMP_MAX_S)
            if factor and self.dose_compensation and duration > 0:  # devuelve el tiempo a los otros accesos
                for other in self._incoming.get(node, []):
                    if other != eid:
                        self._compensate((other, ""), factor, duration)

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
