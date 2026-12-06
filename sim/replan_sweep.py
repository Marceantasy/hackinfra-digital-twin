"""Replanificar la ruta en el camino y aviso anticipado (E4, decisión 0024) contra las estrategias de referencia.

Cada trabajo (escenario, semilla, trayecto) calienta la red una vez y corre todas las variantes sobre copias del MISMO
estado. `L0` = sin aviso previo; `L60` = el aviso llega 60 s antes de la salida (todas las variantes salen igual).
Se compara por `t_real_s` (tiempo desde la salida): con replanificación la ruta final cambia, y la demora respecto de
`t_free` de la ruta final no es comparable.

Uso:
    python -m sim.replan_sweep --seeds 5 6 7 8 --csv research/replan/barrido.csv
"""
from __future__ import annotations

import argparse
import csv
import itertools
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from sim import emergency, engine
from sim.emergency import make_controller
from sim.dose_sweep import SCENARIOS, build
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT
from sim.sweep import default_trips

VARIANTS = [  # (etiqueta, estrategia, aviso previo en s)
    ("L0 ruteo_prioridad", "ruteo_prioridad", 0.0),
    ("L0 ruteo_prioridad_replan", "ruteo_prioridad_replan", 0.0),
    ("L0 vaciado_adaptativo", "vaciado_adaptativo", 0.0),
    ("L0 anticipada_ruteo", "anticipada_ruteo", 0.0),  # la regla de la decisión 0023 (A* + prioridad + Controller)
    ("L0 anticipada_ruteo_spill", "anticipada_ruteo_spill", 0.0),  # la 0023 + verde propagado
    ("L0 anticipada_ruteo_hold", "anticipada_ruteo_hold", 0.0),  # E5: + retener afluentes del arco lleno
    ("L0 adaptativo_ruteo", "adaptativo_ruteo", 0.0),
    ("L0 adaptativo_ruteo_replan", "adaptativo_ruteo_replan", 0.0),
    ("L0 adaptativo_ruteo_spill", "adaptativo_ruteo_spill", 0.0),
    ("L60 adaptativo_ruteo_spill", "adaptativo_ruteo_spill", 60.0),
    ("L60 ruteo_prioridad", "ruteo_prioridad", 60.0),
    ("L60 vaciado_adaptativo", "vaciado_adaptativo", 60.0),
    ("L60 adaptativo_ruteo", "adaptativo_ruteo", 60.0),
    ("L60 adaptativo_ruteo_replan", "adaptativo_ruteo_replan", 60.0),
]


def run_job(data: Path, scenario: str, seed: int, trip: int, labels: list[str] | None, t0: float = 1200) -> list[dict]:
    sim, net, router = build(data, scenario, seed, t0 + 3600)
    sim.dose_compensation = False
    sim.run(t0)
    name, o, d = default_trips(net, router)[trip]
    corridor = corridor_of(net, router.route(o, d))
    rows = []
    for label, strategy, lead in VARIANTS:
        if labels and label not in labels:
            continue
        ctl, _ = make_controller(strategy, sim.t)
        m = measure_strategy(sim, net, router, corridor, o, d, strategy, lead_s=lead, controller=ctl)
        rows.append({"scenario": scenario, "seed": seed, "trip": name, "variant": label, **m})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--scenarios", nargs="+", default=["calibrado", "general125", "general150", "avenida", "entradas"],
                    choices=list(SCENARIOS))
    ap.add_argument("--seeds", type=int, nargs="+", default=[5, 6, 7, 8])
    ap.add_argument("--trips", type=int, nargs="+", default=[0, 1, 2, 3])
    ap.add_argument("--variants", nargs="+", default=None, help="etiquetas, p. ej. 'L0 ruteo_prioridad'")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--replan-gain", type=float, default=None, help="REPLAN_GAIN (fracción del costo restante)")
    ap.add_argument("--replan-min", type=float, default=None, help="REPLAN_MIN_S (s)")
    for n, h in (("k", "SPILL_K"), ("s", "SPILL_S"), ("fill", "SPILL_FILL"), ("hold", "SPILL_HOLD_S"),
                 ("cooldown", "SPILL_COOLDOWN_S")):
        ap.add_argument(f"--spill-{n}", type=float, default=None, help=f"engine.{h} (E4, verde propagado)")
    ap.add_argument("--hold-factor", type=float, default=None, help="emergency.HOLD_FACTOR (E5)")
    ap.add_argument("--spill-unhold", type=float, default=None, help="engine.SPILL_UNHOLD (E5)")
    ap.add_argument("--csv", required=True)
    a = ap.parse_args()
    for n, h in (("k", "SPILL_K"), ("s", "SPILL_S"), ("fill", "SPILL_FILL"), ("hold", "SPILL_HOLD_S"),
                 ("cooldown", "SPILL_COOLDOWN_S")):
        v = getattr(a, f"spill_{n}")
        if v is not None:  # los procesos hijos (fork) heredan estos valores
            setattr(engine, h, int(v) if n == "k" else v)
    if a.hold_factor is not None:
        emergency.HOLD_FACTOR = a.hold_factor
    if a.spill_unhold is not None:
        engine.SPILL_UNHOLD = a.spill_unhold
    if a.replan_gain is not None:  # los procesos hijos (fork) heredan estos valores
        emergency.REPLAN_GAIN = a.replan_gain
    if a.replan_min is not None:
        emergency.REPLAN_MIN_S = a.replan_min
    jobs = list(itertools.product(a.scenarios, a.seeds, a.trips))
    start, rows = time.perf_counter(), []
    with ProcessPoolExecutor(a.jobs) as pool:
        futures = [pool.submit(run_job, Path(a.data), s, seed, t, a.variants) for s, seed, t in jobs]
        for n, f in enumerate(as_completed(futures), 1):
            rows += f.result()
            print(f"{n}/{len(jobs)} trabajos · {time.perf_counter() - start:.0f} s", flush=True)
    rows.sort(key=lambda r: (r["scenario"], r["seed"], r["trip"], r["variant"]))
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} corridas → {a.csv}")


if __name__ == "__main__":
    main()
