"""API del sandbox (decisión 0006), conectada al motor real (sim/).

- Una simulación compartida (demo de un solo usuario) que avanza en tiempo real × `speed`.
- Cada TICK_S de reloj se avanza el motor y se envía un frame a todos los clientes del WebSocket.
- La demanda de fondo se agenda por bloques (CHUNK_S) siguiendo el perfil punta/valle en ciclo,
  así la simulación puede correr indefinidamente.
- Datos: `DATA_DIR` (variable de entorno). Por defecto usa `data/` si existe `data/network.geojson`;
  si no, `data/mock/`.
- `POST /trip` mide un viaje de emergencia sobre una copia del estado actual y, si `inject`, lo agrega
  a la simulación en vivo para verlo en el stream (`special`). Estrategias `ruteo` (referencia: ruta con tráfico, sin prioridad; decisión 0026), `base` (ruta estática),
  `anticipada_ruteo` y `agente_ruteo` (decisión 0023); cualquier otra → 422.

Uso:  uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import math
import os
import random
import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from sim.coverage import THRESHOLDS_S, compute_coverage, edge_costs
from sim.demand import load_demand, load_profile, schedule_background
from sim.emergency import MAX_TRIP_S, TripError, advance, inject_vehicle, make_controller, run_trip
from sim.frames import SmoothFrames
from sim.scenario import build_scenario, summary

log = logging.getLogger("sandbox.api")

ROOT = Path(__file__).resolve().parent.parent
MOCK = ROOT / "data" / "mock"
TICK_S = float(os.environ.get("SIM_TICK_S", 0.25))  # segundos de reloj entre pasos/frames
CHUNK_S = 900.0  # bloque de demanda agendada (15 min simulados)
PURGE_S = 300.0  # los viajes terminados hace más de esto se borran de memoria (quedan en los contadores)
# En vivo, la punta no dura para siempre: 1 h de punta + 1 h de valle y luego la simulación se reinicia sola.
# Con la demanda calibrada (100 % = punta real), una punta sostenida por horas satura la red (research/calibracion.md).
LIVE_RESET_MAX_WAIT_S = 1800.0  # si hay una emergencia en camino, el reinicio la espera hasta esto
# La red se precalienta al iniciar (y al mover el slider): sin esto parte vacía y tarda ~30 min simulados en cargarse.
WARMUP_S = 1800.0  # 30 min: con 150 % la saturación ya se ve al abrir; quedan 30 min de punta antes del valle

# Solo lo que ofrece la demo (decisión 0023): la base es contra lo que se compara; las demás variantes quedan en el
# motor para reproducir los experimentos, pero la API no las acepta.
Strategy = Literal["base", "ruteo", "anticipada_ruteo", "agente_ruteo"]
# Contra lo que compara la demo (decisión 0026): la ruta que haría un Waze (A* con las colas de ahora), sin prioridad.
# `base` (ruta estática, sin tráfico) queda en el motor y en la API para reproducir los experimentos, pero no es la referencia.
BASELINE_STRATEGY = "ruteo"
VehicleType = Literal["ambulancia", "bomberos"]


def default_data_dir() -> Path:
    env = os.environ.get("DATA_DIR")
    if env:
        return Path(env)
    real = ROOT / "data"
    return real if (real / "network.geojson").exists() else MOCK


class SimStart(BaseModel):
    demand_mult: float = Field(1.0, ge=0.0, le=3.0)
    period: Literal["punta", "valle"] = "punta"
    seed: int = 42


class SimControl(BaseModel):
    action: Literal["play", "pause"]
    speed: float = Field(1.0, gt=0, le=100)


class TripRequest(BaseModel):
    vehicle_type: VehicleType = "ambulancia"
    origin: tuple[float, float]  # [lat, lon]
    dest: tuple[float, float]  # [lat, lon]
    strategy: Strategy = "base"
    inject: bool = True  # agregarlo también a la simulación en vivo


# ── Turno de llamadas SAMU (F2, docs/handoff-funcionalidades.md, decisión 0025) ──────────────────────────────
SHIFT_THRESHOLD_S = 240.0  # SUPUESTO (0025): tramo de viaje urbano ≤ 4 min, la mitad del presupuesto de 8 min del SAMU
SHIFT_MIN_DIST_M = 500.0  # destinos al azar a al menos esta distancia de la base
SHIFT_BASES = [  # research/bases-emergencia.md (OSM)
    ("Hospital de Carabineros", -33.44987, -70.60895, "ambulancia"),
    ("1.ª Cía. Bomberos de Ñuñoa", -33.45266, -70.60860, "bomberos"),
    ("2.ª Cía. Bomberos de Ñuñoa", -33.45264, -70.60892, "bomberos"),
    ("5.ª Cía. Bomberos de Ñuñoa", -33.46269, -70.60567, "bomberos"),
]


class CallsStart(BaseModel):
    rate_per_h: float = Field(12.0, gt=0, le=30)  # cada despacho detiene el reloj ~0,3 s: con más de 30/h se nota
    strategy: Strategy = "anticipada_ruteo"  # decisión 0023: el mejor método; agente_ruteo con la caché vacía frena el reloj
    mix: dict[VehicleType, float] = {"ambulancia": 0.7, "bomberos": 0.3}
    seed: int = 7


def _dist_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111_320


class CallShift:
    """Llamadas que aparecen solas (Poisson) desde las bases reales hacia destinos al azar del área.
    Usa su propio generador aleatorio (no `sim.rng`), así no altera el tráfico de fondo ni la reproducibilidad."""

    def __init__(self) -> None:
        self.gen = 0
        self.reset()

    def reset(self) -> None:
        self.gen += 1  # las llamadas en curso de un turno anterior se descartan al terminar
        self.running = False
        self.params: CallsStart | None = None
        self.rng: random.Random | None = None
        self.next_t: float | None = None
        self.last_t: float | None = None
        self.shift_id: str | None = None
        self.n_called = 0
        self.records: list[dict] = []
        self.failed = 0
        # Reloj propio del turno: el ciclo punta + valle reinicia `sim.t` cada 2 h, así que todo se guarda en
        # tiempo del turno (`sim.t + offset`), que nunca retrocede. `epoch` cuenta esos reinicios.
        self.offset = 0.0
        self.epoch = 0

    def start(self, params: CallsStart, t: float) -> None:
        self.reset()
        self.running, self.params, self.rng = True, params, random.Random(params.seed)
        self.shift_id = f"{time.time():.0f}-{self.gen}"  # único aunque la API se reinicie (lo usa el contador F4)
        self.next_t, self.last_t = t + self._gap(), t

    def _gap(self) -> float:
        return self.rng.expovariate(self.params.rate_per_h / 3600.0)

    def tick(self, t: float, net) -> list[dict]:
        """Llamadas que tocan hasta el instante `t` (se llama desde el bucle en vivo, con el candado)."""
        if not self.running:
            return []
        if self.sync(t):
            self.next_t = t + self._gap()
        out = []
        while t >= self.next_t:
            out.append(self._make_call(self.next_t, net))
            self.next_t += self._gap()
        return out

    def sync(self, t: float) -> bool:
        """Detecta que la simulación se reinició (el reloj retrocedió) y corre el desfase. True si se reinició."""
        restarted = self.last_t is not None and t < self.last_t
        if restarted:
            self.offset += self.last_t - t
            self.epoch += 1
        self.last_t = t
        return restarted

    def _make_call(self, t_call: float, net) -> dict:
        p_amb = self.params.mix.get("ambulancia", 0.0) / max(1e-9, sum(self.params.mix.values()))
        vtype = "ambulancia" if self.rng.random() < p_amb else "bomberos"
        bases = [b for b in SHIFT_BASES if b[3] == vtype] or SHIFT_BASES
        label, lat, lon, _ = self.rng.choice(bases)
        o_node = net.nearest_node(lat, lon)
        o_xy = net.node_xy[o_node]
        nodes = sorted(net.node_xy)
        dest = None
        for _ in range(60):
            cand = self.rng.choice(nodes)
            if _dist_m(net.node_xy[cand], o_xy) >= SHIFT_MIN_DIST_M:
                dest = cand
                break
        if dest is None:  # red chica: el nodo más lejano
            dest = max(nodes, key=lambda n: _dist_m(net.node_xy[n], o_xy))
        d_xy = net.node_xy[dest]
        self.n_called += 1
        return {"gen": self.gen, "epoch": self.epoch, "n": self.n_called, "t_call": round(t_call + self.offset, 1), "vehicle_type": vtype,
                "origin_label": label, "origin": (o_xy[1], o_xy[0]), "dest": (d_xy[1], d_xy[0]), "dest_node": dest}

    def stats(self, t: float) -> dict:
        if self.running:
            self.sync(t)
        t = t + self.offset  # tiempo del turno
        arrived = [r for r in self.records if r["t_arrive"] <= t]

        def agg(travel_key: str, delay_key: str) -> dict:
            if not arrived:
                return {"pct_under": None, "mean_delay_s": None, "p90_travel_s": None}
            tr = sorted(r[travel_key] for r in arrived)
            return {"pct_under": round(100 * sum(x <= SHIFT_THRESHOLD_S for x in tr) / len(tr), 1),
                    "mean_delay_s": round(sum(r[delay_key] for r in arrived) / len(arrived), 1),
                    "p90_travel_s": round(tr[min(len(tr) - 1, int(math.ceil(0.9 * len(tr))) - 1)], 1)}

        recent = sorted(self.records, key=lambda r: -r["t_call"])[:8]
        return {"running": self.running, "shift_id": self.shift_id, "strategy": self.params.strategy if self.params else None,
                "rate_per_h": self.params.rate_per_h if self.params else None, "threshold_s": SHIFT_THRESHOLD_S,
                "n_called": self.n_called, "n_measured": len(self.records), "n_arrived": len(arrived), "failed": self.failed,
                "chosen": agg("travel_s", "delay_s"), "base": agg("base_travel_s", "base_delay_s"),
                "recent": [{**{k: r[k] for k in ("vehicle_id", "vehicle_type", "origin", "dest_node", "t_call",
                                                  "travel_s", "delay_s", "base_travel_s", "base_delay_s")},
                            "arrived": r["t_arrive"] <= t} for r in recent]}


class SimManager:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.clients: set[WebSocket] = set()
        self.running = False
        self.speed = 1.0
        self.busy = 0  # viajes en cálculo: mientras tanto el reloj no avanza, pero los frames se siguen enviando
        self._trip_lock = asyncio.Lock()  # un viaje a la vez: cada uno copia el estado que deja el anterior
        # Protege el cambio de simulación (start) frente al bucle en vivo: /sim/start corre en otro hilo y el
        # precalentamiento tarda ~0,5 s. Reentrante porque step() puede reiniciar el ciclo llamando a start().
        self._lock = threading.RLock()
        self.shift = CallShift()  # turno de llamadas SAMU (F2)
        self._pending_calls: list[dict] = []
        self._call_tasks: set[asyncio.Task] = set()  # referencias vivas de las llamadas en curso
        self.start(SimStart())

    def start(self, params: SimStart) -> None:
        """Arma y precalienta la simulación nueva APARTE y recién al final la publica, de una vez y con el
        candado. Mientras tanto, el bucle en vivo y los despachos siguen usando la anterior sin interferencias."""
        sc = build_scenario(self.data_dir, params.demand_mult, params.period, params.seed, horizon_s=CHUNK_S)
        sc.sim.purge_completed_s = PURGE_S  # memoria acotada: la demo puede correr horas
        od = load_demand(self.data_dir / "demand.csv")
        profile, bin_s = load_profile(self.data_dir / "demand_profile.json", params.period)
        if params.period == "punta":  # en vivo: después de la punta viene el valle (la red se descarga)
            valle, _ = load_profile(self.data_dir / "demand_profile.json", "valle")
            profile = profile + valle
        scheduled = self._schedule(sc, od, profile, bin_s, params.demand_mult, CHUNK_S, WARMUP_S)
        sc.sim.run(WARMUP_S)
        frames = SmoothFrames(sc.net)
        with self._lock:
            self.params, self.sc, self._od, self._profile, self._bin_s = params, sc, od, profile, bin_s
            # ciclo en vivo = largo del perfil (1 h de punta + 1 h de valle con los datos reales)
            self.cycle_s = len(profile) * bin_s
            self.scheduled_until = scheduled
            self.frames = frames
            self.controllers = {}  # vid -> Controller de las emergencias en vivo (anticipada_ruteo, agente_ruteo)
            self.running = True

    @staticmethod
    def _schedule(sc, od, profile, bin_s, demand_mult, scheduled_until, until) -> float:
        """Agenda demanda de fondo por bloques hasta cubrir `until`; devuelve hasta dónde quedó agendada."""
        while scheduled_until < until + CHUNK_S / 2:
            k = int(scheduled_until // bin_s)
            schedule_background(sc.sim, sc.net, od, CHUNK_S, demand_mult, [profile[k % len(profile)]], CHUNK_S,
                                t0=scheduled_until, router=sc.router)
            scheduled_until += CHUNK_S
        return scheduled_until

    def _ensure_demand(self, until: float) -> None:
        with self._lock:
            self.scheduled_until = self._schedule(self.sc, self._od, self._profile, self._bin_s,
                                                  self.params.demand_mult, self.scheduled_until, until)

    def step(self, wall_dt: float) -> None:
        with self._lock:
            self._step(wall_dt)

    def _step(self, wall_dt: float) -> None:
        if not self.running or self.busy:
            return
        sim = self.sc.sim
        if sim.t >= self.cycle_s:  # fin del ciclo punta + valle: se reinicia con los mismos parámetros...
            en_camino = any(v.special and v.t_end is None for v in sim.vehicles.values())
            if not en_camino or sim.t >= self.cycle_s + LIVE_RESET_MAX_WAIT_S:  # ...salvo que haya una emergencia en camino
                running = self.running
                self.start(self.params)
                self.running = running
        target = self.sc.sim.t + wall_dt * self.speed
        self._ensure_demand(target)
        advance(self.sc.sim, target, self.controllers)
        for vid in [v for v, c in self.controllers.items() if self.sc.sim.vehicles[v].t_end is not None and not c.since]:
            del self.controllers[vid]  # la emergencia llegó y su controlador ya soltó los verdes
        self._pending_calls.extend(self.shift.tick(self.sc.sim.t, self.sc.net))

    # ---------- turno de llamadas SAMU (F2) ----------
    def pop_calls(self) -> list[dict]:
        """Llamadas por despachar. Las que quedaron de antes de un reinicio de la simulación se descartan: su
        hora y su origen eran de otro estado del tráfico."""
        with self._lock:
            out, self._pending_calls = self._pending_calls, []
            return [c for c in out if c["gen"] == self.shift.gen and c["epoch"] == self.shift.epoch]

    def stop_shift(self) -> None:
        with self._lock:
            self.shift.reset()
            self._pending_calls.clear()

    async def run_call(self, call: dict) -> None:
        """Despacha una llamada por el mismo camino que POST /trip: la base sin inyectar y después la estrategia
        (inyectada), las dos desde el mismo estado. Si el turno cambió mientras tanto, se descarta."""
        with self._lock:
            self.shift.sync(self.sc.sim.t)
            if call["gen"] != self.shift.gen or call["epoch"] != self.shift.epoch:
                return
        strategy = self.shift.params.strategy if self.shift.params else "anticipada_ruteo"
        common = {"vehicle_type": call["vehicle_type"], "origin": call["origin"], "dest": call["dest"]}
        try:
            if strategy == BASELINE_STRATEGY:  # una sola medición, inyectada (se ve en el mapa)
                base = chosen = await self.trip(TripRequest(**common, strategy=BASELINE_STRATEGY, inject=True))
            else:  # como la vista comparativa: la base sin inyectar y luego la estrategia, una tras otra
                base = await self.trip(TripRequest(**common, strategy=BASELINE_STRATEGY, inject=False))
                chosen = await self.trip(TripRequest(**common, strategy=strategy, inject=True))
        except (TripError, NotImplementedError):
            with self._lock:
                if call["gen"] == self.shift.gen:
                    self.shift.failed += 1
            return
        with self._lock:
            sh = self.shift
            sh.sync(self.sc.sim.t)
            # turno detenido, o la simulación se reinició entre la llamada y la medición: no se mezclan relojes
            if call["gen"] != sh.gen or call["epoch"] != sh.epoch:
                return
            sh.records.append({
                "vehicle_id": chosen["vehicle_id"], "vehicle_type": call["vehicle_type"], "origin": call["origin_label"],
                "dest_node": chosen["dest_node"], "t_call": call["t_call"],
                "t_arrive": chosen["t_start"] + chosen["t_real_s"] + sh.offset,
                "travel_s": chosen["t_real_s"], "delay_s": chosen["delay_s"],
                "base_travel_s": base["t_real_s"], "base_delay_s": base["delay_s"]})

    def launch_call(self, call: dict) -> None:
        task = asyncio.create_task(self.run_call(call))
        self._call_tasks.add(task)

        def done(t: asyncio.Task) -> None:
            self._call_tasks.discard(t)
            if not t.cancelled() and t.exception() is not None:
                log.error("Falló una llamada del turno", exc_info=t.exception())

        task.add_done_callback(done)

    def calls_stats(self) -> dict:
        with self._lock:
            return self.shift.stats(self.sc.sim.t)

    async def trip(self, req: "TripRequest") -> dict:
        """Mide el viaje sobre una copia del tráfico en otro hilo, sin congelar el streaming.

        Mientras se calcula, el reloj de la simulación se detiene (`busy`) para que el estado no cambie
        bajo la copia; los frames se siguen enviando. Luego se inyecta la emergencia en el mismo instante
        medido, así lo que se ve en el mapa coincide con el resultado.
        """
        async with self._trip_lock:
            with self._lock:  # toma la simulación vigente y agenda su demanda futura sin cruzarse con un start()
                sc = self.sc
                sim, net = sc.sim, sc.net
                self._ensure_demand(sim.t + MAX_TRIP_S)  # la copia necesita la demanda futura ya agendada
            o, d = net.nearest_node(*req.origin), net.nearest_node(*req.dest)
            self._trip_n = getattr(self, "_trip_n", 0) + 1
            vid = f"{req.vehicle_type}_{self._trip_n}"
            self.busy += 1
            try:
                result = await asyncio.to_thread(run_trip, sim, net, sc.router, req.vehicle_type, o, d,
                                                 req.strategy, vid=vid,
                                                 live_controllers=dict(self.controllers))
                with self._lock:
                    injected = req.inject and self.sc is sc  # si reiniciaron la simulación mientras tanto, no se inyecta
                    if injected:
                        inject_vehicle(sim, result["route"], req.vehicle_type, req.strategy, vid, net=net)
                        ctl, _ = make_controller(req.strategy, sim.t, live=True)
                        if ctl:
                            self.controllers[vid] = ctl
            finally:
                self.busy -= 1
            return {**result, "origin_node": o, "dest_node": d, "injected": injected}

    async def coverage(self, lat: float, lon: float, thresholds_s: tuple[float, ...] | None = None) -> dict:
        """Isócronas desde el cruce más cercano. Los costos se leen con el candado (610 arcos, rápido);
        el Dijkstra va fuera, en otro hilo, para no frenar el bucle en vivo (ver hotfix #32)."""
        with self._lock:
            sim, net = self.sc.sim, self.sc.net
            base, prio = edge_costs(sim)
            t = sim.t
            edges = [(e.id, e.u, e.v, e.length_m) for e in sim.edges.values()]
        origin = net.nearest_node(lat, lon)
        res = await asyncio.to_thread(compute_coverage, edges, base, prio, origin, thresholds_s or THRESHOLDS_S)
        return {"origin_node": origin, "t": round(t, 1), **res}

    def frame(self) -> dict:
        with self._lock:
            return self.frames.build(self.sc.sim)

    def state(self) -> dict:
        with self._lock:  # se llama desde otros hilos (/sim/state, /sim/start, /sim/control)
            return {"running": self.running, "speed": self.speed, "params": self.params.model_dump(),
                    "data_dir": str(self.data_dir.relative_to(ROOT) if self.data_dir.is_relative_to(ROOT) else self.data_dir),
                    "network": self.sc.info, "summary": summary(self.sc.sim), "clients": len(self.clients)}

    async def broadcast(self) -> None:
        if not self.clients:
            return
        msg = json.dumps(self.frame())
        for ws in list(self.clients):
            try:
                await ws.send_text(msg)
            except Exception:
                self.clients.discard(ws)


mgr: SimManager | None = None


async def _sim_loop() -> None:
    while True:
        await asyncio.sleep(TICK_S)
        try:
            mgr.step(TICK_S)
            for call in mgr.pop_calls():  # turno SAMU (F2): cada llamada se despacha aparte, sin congelar el stream
                mgr.launch_call(call)
            await mgr.broadcast()
        except Exception:  # un error en un paso no puede matar la demo en vivo: se registra y se sigue
            log.exception("Error en el bucle en vivo; se continúa con el siguiente paso")


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    global mgr
    mgr = SimManager(default_data_dir())
    task = asyncio.create_task(_sim_loop())
    yield
    task.cancel()


app = FastAPI(title="Sandbox de tráfico para emergencias", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"ok": True, "mode": "sim", "data_dir": mgr.state()["data_dir"]}


@app.get("/network")
def network():
    return json.loads((mgr.data_dir / "network.geojson").read_text(encoding="utf-8"))


@app.get("/signals")
def signals():
    """Programación efectiva (incluye los semáforos por defecto generados por el motor)."""
    return {n: {"cycle_s": s.cycle_s, "offset_s": s.offset_s,
                "phases": [{"green_s": g, "movements": sorted([list(m) for m in movs])} for g, movs in s.phases]}
            for n, s in mgr.sc.sim.signals.items()}


@app.get("/sim/state")
def sim_state():
    return mgr.state()


@app.post("/sim/start")
def sim_start(req: SimStart):
    # el turno se detiene aquí (y no en SimManager.start, que también corre al reiniciar el ciclo cada 2 h)
    mgr.stop_shift()
    mgr.start(req)
    return {"ok": True, **mgr.state()}


@app.post("/calls/start")
def calls_start(req: CallsStart):
    with mgr._lock:
        mgr.shift.start(req, mgr.sc.sim.t)
        mgr._pending_calls.clear()
    return mgr.calls_stats()


@app.post("/calls/stop")
def calls_stop():
    mgr.stop_shift()
    return mgr.calls_stats()


@app.get("/calls/stats")
def calls_stats():
    return mgr.calls_stats()


@app.post("/sim/control")
def sim_control(req: SimControl):
    mgr.running = req.action == "play"
    mgr.speed = req.speed
    return {"ok": True, **mgr.state()}


@app.post("/trip")
async def trip(req: TripRequest):
    # El cálculo corre en otro hilo con el reloj detenido (SimManager.trip). Antes, como función síncrona,
    # FastAPI la ejecutaba en otro hilo mientras el bucle avanzaba el mismo estado (IndexError en el motor).
    try:
        return await mgr.trip(req)
    except NotImplementedError as e:
        raise HTTPException(501, str(e))
    except TripError as e:
        raise HTTPException(422, str(e))


@app.get("/coverage")
async def coverage(lat: float, lon: float, vehicle_type: VehicleType = "ambulancia", thresholds: str = ""):
    """Tiempo de llegada a cada arco desde el cruce más cercano a (lat, lon), sin y con prioridad. `vehicle_type`
    se acepta por contrato; hoy ambos tipos usan los mismos costos. `thresholds`: umbrales en segundos separados por
    coma (opcional, hasta 4, entre 30 y 1800; por defecto 120,180,240). El área mide ~1,6 km, así que a 8 min ya se cubre
    toda la red."""
    try:
        ths = tuple(sorted(float(x) for x in thresholds.split(",") if x.strip()))
    except ValueError:
        raise HTTPException(422, "thresholds debe ser una lista de segundos separados por coma")
    if len(ths) > 4 or any(not 30 <= t <= 1800 for t in ths):
        raise HTTPException(422, "thresholds: hasta 4 valores entre 30 y 1800 s")
    return await mgr.coverage(lat, lon, ths or None)


@app.websocket("/sim/stream")
async def sim_stream(ws: WebSocket):
    await ws.accept()
    mgr.clients.add(ws)
    try:
        await ws.send_text(json.dumps(mgr.frame()))
        while True:
            await ws.receive_text()  # mensajes del cliente se ignoran; sirve para detectar desconexión
    except WebSocketDisconnect:
        pass
    finally:
        mgr.clients.discard(ws)
