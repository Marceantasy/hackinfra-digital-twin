"""API del sandbox (decisión 0006), conectada al motor real (sim/).

- Una simulación compartida (demo de un solo usuario) que avanza en tiempo real × `speed`.
- Cada TICK_S de reloj se avanza el motor y se envía un frame a todos los clientes del WebSocket.
- La demanda de fondo se agenda por bloques (CHUNK_S) siguiendo el perfil punta/valle en ciclo,
  así la simulación puede correr indefinidamente.
- Datos: `DATA_DIR` (variable de entorno). Por defecto usa `data/` si existe `data/network.geojson`;
  si no, `data/mock/`.
- `POST /trip` sigue en modo MOCK hasta la Fase 3 (vehículo de emergencia).

Uso:  uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from sim.demand import load_demand, load_profile, schedule_background
from sim.frames import build_frame
from sim.scenario import build_scenario, summary

ROOT = Path(__file__).resolve().parent.parent
MOCK = ROOT / "data" / "mock"
TICK_S = float(os.environ.get("SIM_TICK_S", 0.25))  # segundos de reloj entre pasos/frames
CHUNK_S = 900.0  # bloque de demanda agendada (15 min simulados)

Strategy = Literal["base", "prioridad", "ruteo", "ola_verde"]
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


class SimManager:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.clients: set[WebSocket] = set()
        self.running = False
        self.speed = 1.0
        self.start(SimStart())

    def start(self, params: SimStart) -> None:
        self.params = params
        self.sc = build_scenario(self.data_dir, params.demand_mult, params.period, params.seed, horizon_s=CHUNK_S)
        self._od = load_demand(self.data_dir / "demand.csv")
        self._profile, self._bin_s = load_profile(self.data_dir / "demand_profile.json", params.period)
        self.scheduled_until = CHUNK_S
        self.running = True

    def _ensure_demand(self, until: float) -> None:
        while self.scheduled_until < until + CHUNK_S / 2:
            k = int(self.scheduled_until // self._bin_s)
            schedule_background(self.sc.sim, self.sc.net, self._od, CHUNK_S, self.params.demand_mult,
                                [self._profile[k % len(self._profile)]], CHUNK_S, t0=self.scheduled_until,
                                router=self.sc.router)
            self.scheduled_until += CHUNK_S

    def step(self, wall_dt: float) -> None:
        if not self.running:
            return
        target = self.sc.sim.t + wall_dt * self.speed
        self._ensure_demand(target)
        self.sc.sim.run(target)

    def frame(self) -> dict:
        return build_frame(self.sc.sim, self.sc.net)

    def state(self) -> dict:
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
        mgr.step(TICK_S)
        await mgr.broadcast()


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
def trip(req: TripRequest):
    # MOCK hasta la Fase 3 (vehículo de emergencia en el motor)
    results = json.loads((MOCK / "trip_results.json").read_text(encoding="utf-8"))
    for r in results:
        if r["strategy"] == req.strategy and r["vehicle_type"] == req.vehicle_type:
            return {**r, "mock": True}
    return {**results[0], "mock": True}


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
