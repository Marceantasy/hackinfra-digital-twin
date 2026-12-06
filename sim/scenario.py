"""Arma una simulación completa desde los archivos de data/ (o de data/mock/).

Uso por línea de comandos:
    python -m sim.scenario --data data/mock --minutes 15 --mult 1.0 --period punta --out outputs/frames.jsonl
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path

from sim.demand import Router, load_demand, load_profile, schedule_background
from sim.engine import Simulation
from sim.frames import build_frame
from sim.network import Network, load_network, load_signals

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Scenario:
    sim: Simulation
    net: Network
    router: Router
    info: dict


def build_scenario(data_dir: str | Path = ROOT / "data" / "mock", demand_mult: float = 1.0,
                   period: str = "punta", seed: int = 42, horizon_s: float = 3600.0) -> Scenario:
    d = Path(data_dir)
    net = load_network(d / "network.geojson")
    signals = load_signals(d / "signals.json", net)
    sim = Simulation(list(net.edges.values()), signals, stops=net.stops, give_ways=net.give_ways,
                     minor_edges=net.minor_edges, seed=seed)
    router = Router(net)
    profile, bin_s = load_profile(d / "demand_profile.json", period)
    info = schedule_background(sim, net, load_demand(d / "demand.csv"), horizon_s, demand_mult, profile, bin_s,
                               router=router)
    info.update({"edges": len(net.edges), "nodes": len(net.node_xy), "signals": len(signals),
                 "stops": len(net.stops), "give_ways": len(net.give_ways)})
    return Scenario(sim, net, router, info)


def summary(sim: Simulation) -> dict:
    """Resumen global. Incluye los viajes ya purgados de memoria (`sim.purge_completed_s`)."""
    done = [sim.vehicles[v] for v in sim.completed]
    n_done = len(done) + sim.n_purged
    tt_sum = sum(v.t_end - v.t_spawn for v in done) + sim.purged_tt_sum
    started = sum(1 for v in sim.vehicles.values() if v.t_spawn <= sim.t) + sim.n_purged
    return {"t": sim.t, "trips_started": started, "trips_completed": n_done,
            "trips_pending": started - n_done,
            "mean_travel_time_s": round(tt_sum / n_done, 1) if n_done else None,
            "max_occupancy": max((len(e.queue) / e.storage for e in sim.edges.values()), default=0)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "mock"))
    ap.add_argument("--minutes", type=float, default=15)
    ap.add_argument("--mult", type=float, default=1.0)
    ap.add_argument("--period", default="punta", choices=["punta", "valle"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--frame-every", type=float, default=5.0, help="segundos simulados entre frames")
    ap.add_argument("--out", default=None, help="archivo .jsonl de frames (opcional)")
    a = ap.parse_args()

    sc = build_scenario(a.data, a.mult, a.period, a.seed, horizon_s=a.minutes * 60)
    print("escenario:", json.dumps(sc.info))
    t0 = time.perf_counter()
    fh = open(a.out, "w", encoding="utf-8") if a.out else None
    t = 0.0
    while t < a.minutes * 60:
        t += a.frame_every
        sc.sim.run(t)
        if fh:
            fh.write(json.dumps(build_frame(sc.sim, sc.net)) + "\n")
    if fh:
        fh.close()
    print("resumen:", json.dumps(summary(sc.sim)), f"({time.perf_counter() - t0:.2f}s de cómputo)")


if __name__ == "__main__":
    main()
