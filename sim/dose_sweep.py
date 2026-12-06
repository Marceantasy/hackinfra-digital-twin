"""Grilla de parámetros de la dosificación móvil en escenarios congestionados.

Grilla: k (cruces de anticipación) × r (radio BFS) × intensidad (f0, lambda) × compensación.
Cada trabajo (escenario, semilla, trayecto) calienta la red una vez y corre toda la grilla sobre copias
del MISMO estado (decisión 0010), comparando contra k = 0. Cada corrida se escribe apenas termina.

Escenarios (SUPUESTO): `generalNNN` multiplica toda la demanda; `avenida` duplica los pares OD que usan
Irarrázaval; `entradas` duplica los que entran a ella desde una calle lateral.

Con `--flush` barre en cambio el vaciado de la ruta: k × w (verde extra) × compensación.

Uso:
    python -m sim.dose_sweep --jobs 10 --csv research/dosificacion.csv
    python -m sim.dose_sweep --flush --k 2 3 5 8 --csv research/vaciado.csv
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from sim.demand import ODPair, Router, load_demand, load_profile, schedule_background
from sim.engine import Simulation
from sim.metrics import corridor_of, measure_strategy
from sim.network import load_network, load_signals
from sim.scenario import ROOT
from sim.sweep import default_trips

SCENARIOS = {  # nombre -> (multiplicador general, pares que se duplican)
    "calibrado": (0.55, None),  # punta observada según research/calibracion.md (main)
    "general125": (1.25, None),
    "general150": (1.5, None),
    "avenida": (1.0, "usa"),
    "entradas": (1.0, "entra"),
}
INTENSITIES = {"muysuave": (0.5, 2.0), "suave": (0.8, 2.0), "total": (1.0, math.inf)}  # (f0, lambda)
AVENUE = "Irarr"
PARTS = ROOT / "outputs" / "dose_parts"


def build(data: Path, scenario: str, seed: int, horizon_s: float):
    mult, boost = SCENARIOS[scenario]
    net = load_network(data / "network.geojson")
    sim = Simulation(list(net.edges.values()), load_signals(data / "signals.json", net), stops=net.stops,
                     give_ways=net.give_ways, minor_edges=net.minor_edges, seed=seed)
    router = Router(net)
    av = {e for e in net.edges if AVENUE in net.names.get(e, "")}

    def boosted(p: ODPair) -> bool:
        route = router.route(p.origin, p.dest) or []
        if boost == "usa":
            return bool(av.intersection(route))
        return any(a not in av and b in av for a, b in zip(route, route[1:]))

    od = load_demand(data / "demand.csv")
    if boost:
        od = [ODPair(p.origin, p.dest, p.veh_per_h * (2 if boosted(p) else 1)) for p in od]
    profile, bin_s = load_profile(data / "demand_profile.json", "punta")
    schedule_background(sim, net, od, horizon_s, mult, profile, bin_s, router=router)
    return sim, net, router


def run_job(data: Path, scenario: str, seed: int, trip: int, combos: list[tuple], strategy: str, t0: float,
            flush: bool = False) -> Path:
    sim, net, router = build(data, scenario, seed, t0 + 3600)
    sim.run(t0)
    name, o, d = default_trips(net, router)[trip]
    corridor = corridor_of(net, router.route(o, d))
    PARTS.mkdir(parents=True, exist_ok=True)
    part = PARTS / f"{'vaciado_' if flush else ''}{strategy}_{scenario}_{seed}_{trip}.csv"
    writer = None
    with open(part, "w", newline="", encoding="utf-8") as fh:
        for combo in [None] + combos:
            dose = fl = None
            if combo is None:
                params = {"k": 0, "r": 0, "intensity": "-", "w": 0.0, "comp": 0}
            elif flush:
                k, w, comp = combo
                params, fl = {"k": k, "r": 0, "intensity": "-", "w": w, "comp": comp}, (k, w)
            else:
                k, r, intensity, comp = combo
                params, dose = {"k": k, "r": r, "intensity": intensity, "w": 0.0, "comp": comp}, (k, r, *INTENSITIES[intensity])
            sim.dose_compensation = bool(params["comp"])
            m = measure_strategy(sim, net, router, corridor, o, d, strategy, dose=dose, flush=fl)
            row = {"scenario": scenario, "seed": seed, "trip": name, **params, **m}
            if writer is None:
                writer = csv.DictWriter(fh, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            fh.flush()
    return part


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--scenarios", nargs="+", default=list(SCENARIOS), choices=list(SCENARIOS))
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--trips", type=int, nargs="+", default=[0, 1, 2, 3])
    ap.add_argument("--k", type=int, nargs="+", default=[2, 3, 5, 8])
    ap.add_argument("--r", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    ap.add_argument("--intensities", nargs="+", default=list(INTENSITIES), choices=list(INTENSITIES))
    ap.add_argument("--comp", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--flush", action="store_true", help="barre el vaciado (k × w × compensación)")
    ap.add_argument("--w", type=float, nargs="+", default=[0.3, 0.6, 1.0, 2.0])
    ap.add_argument("--strategy", default="prioridad")
    ap.add_argument("--t0", type=float, default=1200)
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--csv", default=str(ROOT / "research" / "dosificacion.csv"))
    a = ap.parse_args()

    start = time.perf_counter()
    combos = list(itertools.product(a.k, a.w, a.comp) if a.flush else itertools.product(a.k, a.r, a.intensities, a.comp))
    jobs = list(itertools.product(a.scenarios, a.seeds, a.trips))
    print(f"{len(combos)} combinaciones × {len(jobs)} trabajos = {(len(combos) + 1) * len(jobs)} corridas", flush=True)
    parts = []
    with ProcessPoolExecutor(a.jobs) as pool:
        futures = [pool.submit(run_job, Path(a.data), s, seed, t, combos, a.strategy, a.t0, a.flush) for s, seed, t in jobs]
        for n, f in enumerate(as_completed(futures), 1):
            parts.append(f.result())
            print(f"{n}/{len(jobs)} trabajos · {time.perf_counter() - start:.0f} s", flush=True)
    rows = []
    for p in sorted(parts):
        with open(p, encoding="utf-8") as fh:
            rows += list(csv.DictReader(fh))
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} corridas → {a.csv}")


if __name__ == "__main__":
    main()
