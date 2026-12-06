"""API del sandbox (decisión 0006), conectada al motor real (sim/).

- Una simulación compartida (demo de un solo usuario) que avanza en tiempo real × `speed`.
- Cada TICK_S de reloj se avanza el motor y se envía un frame a todos los clientes del WebSocket.
- La demanda de fondo se agenda por bloques (CHUNK_S) siguiendo el perfil punta/valle en ciclo,
  así la simulación puede correr indefinidamente.
- Datos: `DATA_DIR` (variable de entorno). Por defecto usa `data/` si existe `data/network.geojson`;
  si no, `data/mock/`.
- `POST /trip` mide un viaje de emergencia sobre una copia del estado actual y, si `inject`, lo agrega
  a la simulación en vivo para verlo en el stream (`special`). Estrategias `base` (referencia),
  `anticipada_ruteo` y `agente_ruteo` (decisión 0023); cualquier otra → 422.

Uso:  uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import threading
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
Strategy = Literal["base", "anticipada_ruteo", "agente_ruteo"]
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
    mgr.start(req)
    return {"ok": True, **mgr.state()}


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
