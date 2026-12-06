"""Vaciado, dosificación y ambos a la vez, desde el mismo estado de tráfico y contra la prioridad sola.

Compensación apagada (sus extensiones competirían con el vaciado en el mismo cruce).

Uso:
    python -m sim.combo_sweep --csv research/combinado.csv
"""
from __future__ import annotations

import argparse
import csv
import itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from sim.dose_sweep import INTENSITIES, SCENARIOS, build
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT
from sim.sweep import default_trips

K, W = 5, 0.6  # mejor vaciado del experimento 2
R = (0, 1)


def variants() -> list[tuple[str, int, str]]:
    """(modo, r, intensidad de la dosificación)."""
    dosed = list(itertools.product(R, INTENSITIES))
    return [("nada", 0, "-"), ("vaciado", 0, "-")] + [(m, r, i) for m in ("dosis", "ambos") for r, i in dosed]


def run_job(scenario: str, seed: int, trip: int, t0: float = 1200) -> list[dict]:
    sim, net, router = build(ROOT / "data", scenario, seed, t0 + 3600)
    sim.dose_compensation = False
    sim.run(t0)
    name, o, d = default_trips(net, router)[trip]
    corridor = corridor_of(net, router.route(o, d))
    rows = []
    for mode, r, intensity in variants():
        dose = (K, r, *INTENSITIES[intensity]) if mode in ("dosis", "ambos") else None
        flush = (K, W) if mode in ("vaciado", "ambos") else None
        m = measure_strategy(sim, net, router, corridor, o, d, "prioridad", dose=dose, flush=flush)
        rows.append({"scenario": scenario, "seed": seed, "trip": name, "mode": mode, "r": r, "intensity": intensity, **m})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 9)))
    ap.add_argument("--jobs", type=int, default=11)
    ap.add_argument("--csv", default=str(ROOT / "research" / "combinado.csv"))
    a = ap.parse_args()
    jobs = list(itertools.product(SCENARIOS, a.seeds, range(4)))
    with ProcessPoolExecutor(a.jobs) as pool:
        rows = [row for part in pool.map(run_job, *zip(*jobs)) for row in part]
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(jobs)} casos, {len(rows)} corridas → {a.csv}")


if __name__ == "__main__":
    main()
