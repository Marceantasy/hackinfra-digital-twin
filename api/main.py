"""API del sandbox (decisión 0006).

Por ahora sirve los MOCKS de data/mock/ para que el frontend se integre desde ya.
Cuando el motor esté listo, cada endpoint se conecta a sim/ manteniendo el mismo contrato.

Uso:  uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
MOCK = ROOT / "data" / "mock"

app = FastAPI(title="Sandbox de tráfico para emergencias")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

Strategy = Literal["base", "prioridad", "ruteo", "ola_verde"]
VehicleType = Literal["ambulancia", "bomberos"]


class SimStart(BaseModel):
    demand_mult: float = 1.0
    period: Literal["punta", "valle"] = "punta"
    seed: int = 42


class SimControl(BaseModel):
    action: Literal["play", "pause"]
    speed: float = 1.0


class TripRequest(BaseModel):
    vehicle_type: VehicleType = "ambulancia"
    origin: tuple[float, float]  # [lat, lon]
    dest: tuple[float, float]  # [lat, lon]
    strategy: Strategy = "base"


STATE = {"running": True, "speed": 1.0, "params": SimStart().model_dump()}


def _load_json(name: str):
    return json.loads((MOCK / name).read_text(encoding="utf-8"))


@app.get("/health")
def health():
    return {"ok": True, "mode": "mock"}


@app.get("/network")
def network():
    return _load_json("network.geojson")


@app.get("/signals")
def signals():
    return _load_json("signals.json")


@app.post("/sim/start")
def sim_start(req: SimStart):
    STATE["params"] = req.model_dump()
    STATE["running"] = True
    return {"ok": True, **STATE}


@app.post("/sim/control")
def sim_control(req: SimControl):
    STATE["running"] = req.action == "play"
    STATE["speed"] = req.speed
    return {"ok": True, **STATE}


@app.post("/trip")
def trip(req: TripRequest):
    for r in _load_json("trip_results.json"):
        if r["strategy"] == req.strategy and r["vehicle_type"] == req.vehicle_type:
            return r
    return _load_json("trip_results.json")[0]


@app.websocket("/sim/stream")
async def sim_stream(ws: WebSocket):
    await ws.accept()
    frames = (MOCK / "frames.jsonl").read_text(encoding="utf-8").splitlines()
    i = 0
    try:
        while True:
            if STATE["running"]:
                await ws.send_text(frames[i % len(frames)])
                i += 1
            await asyncio.sleep(0.5 / max(STATE["speed"], 0.1))
    except WebSocketDisconnect:
        pass
