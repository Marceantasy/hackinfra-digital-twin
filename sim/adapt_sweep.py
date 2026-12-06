"""Vaciado adaptativo contra `prioridad` y el vaciado fijo, desde el mismo estado de tráfico (decisión 0020).

Variantes: `prioridad`, `vaciado_fijo` (k=5, w=0,6) y `adaptativo` con distintos márgenes.
Las semillas de ajuste (1-4) y las de evaluación (5-12) son distintas.

Uso:
    python -m sim.adapt_sweep --seeds 1 2 3 4 --csv research/adaptativo-ajuste.csv
"""
from __future__ import annotations

import argparse
import csv
import itertools
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from sim import engine
from sim.dose_sweep import SCENARIOS, build
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT
from sim.sweep import default_trips


def run_job(data: Path, scenario: str, seed: int, trip: int, margins: list[float], t0: float = 1200) -> list[dict]:
    sim, net, router = build(data, scenario, seed, t0 + 3600)
    sim.dose_compensation = False
    sim.run(t0)
    name, o, d = default_trips(net, router)[trip]
    corridor = corridor_of(net, router.route(o, d))
    variants = [("prioridad", "prioridad", None), ("vaciado_fijo", "prioridad_vaciado", None)]
    variants += [(f"adaptativo_{m:g}", "prioridad", m) for m in margins]
    rows = []
    for label, strategy, adapt in variants:
        m = measure_strategy(sim, net, router, corridor, o, d, strategy, adapt=adapt)
        rows.append({"scenario": scenario, "seed": seed, "trip": name, "variant": label, **m})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--scenarios", nargs="+", default=["calibrado", "general125"], choices=list(SCENARIOS))
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4])
    ap.add_argument("--trips", type=int, nargs="+", default=[0, 1, 2, 3])
    ap.add_argument("--margins", type=float, nargs="+", default=[0.0, 3.0, 6.0])
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--uncert", type=float, default=None, help="ADAPT_UNCERT: margen extra por segundo que falta (E1)")
    ap.add_argument("--no-rearm", action="store_true", help="desactiva el recálculo del verde en cada tramo (E1)")
    ap.add_argument("--no-progress", action="store_true", help="techo fijo de 60 s en lugar de sostener por progreso (E2)")
    ap.add_argument("--stall", type=float, default=None, help="ADAPT_STALL_S: segundos sin avanzar para soltar el verde (E2)")
    ap.add_argument("--cooldown", type=float, default=None, help="ADAPT_COOLDOWN_S (E2)")
    ap.add_argument("--csv", required=True)
    a = ap.parse_args()
    if a.no_progress:
        engine.ADAPT_PROGRESS = False
    if a.stall is not None:
        engine.ADAPT_STALL_S = a.stall
    if a.cooldown is not None:
        engine.ADAPT_COOLDOWN_S = a.cooldown
    if a.uncert is not None:  # los procesos hijos (fork) heredan estos valores
        engine.ADAPT_UNCERT = a.uncert
    if a.no_rearm:
        engine.ADAPT_REARM = False
    jobs = list(itertools.product(a.scenarios, a.seeds, a.trips))
    start, rows = time.perf_counter(), []
    with ProcessPoolExecutor(a.jobs) as pool:
        futures = [pool.submit(run_job, Path(a.data), s, seed, t, a.margins) for s, seed, t in jobs]
        for n, f in enumerate(as_completed(futures), 1):
            rows += f.result()
            print(f"{n}/{len(jobs)} trabajos · {time.perf_counter() - start:.0f} s", flush=True)
    rows.sort(key=lambda r: (r["scenario"], r["seed"], r["trip"], r["variant"]))
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} corridas → {a.csv}")


if __name__ == "__main__":
    main()
