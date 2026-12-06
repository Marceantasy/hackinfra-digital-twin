"""Compara el agente con los algoritmos actuales sobre el MISMO estado de tráfico (decisión 0010).

Uso:
    python -m sim.agent_compare --policies base prioridad ruteo_prioridad anticipada            # sin API
    python -m sim.agent_compare --policies prioridad anticipada agente --seeds 4 5              # con Velum Labs
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean

from sim.agent import Controller, VelumPolicy, follow_recommendation
from sim.dose_sweep import SCENARIOS, build
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT
from sim.sweep import default_trips

# nombre -> (estrategia del motor, vaciado, controlador)
# `dosificacion` usa la mejor combinación validada en mario/dosificacion: k=5, r=0, f0=0,5, lambda=2, compensada
POLICIES = {
    "base": ("base", None, None),
    "prioridad": ("prioridad", None, None),
    "ruteo": ("ruteo", None, None),
    "ruteo_prioridad": ("ruteo_prioridad", None, None),
    "dosificacion": ("prioridad", None, None),
    "vaciado": ("prioridad", (5, 0.6), None),  # k=5, w=0.6 (decisión 0018 en mario/dosificacion)
    "vaciado_agente": ("prioridad", (5, 0.6), "velum"),
    "anticipada_vaciado": ("prioridad", (5, 0.6), "algoritmo"),
    "vaciado_ruteo": ("ruteo_prioridad", (5, 0.6), None),
    "vaciado_agente_ruteo": ("ruteo_prioridad", (5, 0.6), "velum"),
    "anticipada": ("prioridad", None, "algoritmo"),
    "agente": ("prioridad", None, "velum"),
    "anticipada_ruteo": ("ruteo_prioridad", None, "algoritmo"),
    "agente_ruteo": ("ruteo_prioridad", None, "velum"),
}
DOSES = {"dosificacion": (5, 0, 0.5, 2.0)}
COLS = ("delay_s", "stops", "cross_queue_mean", "net_queue_mean", "bg_total_delay_s")


def summarize(rows: list[dict], ref: str = "prioridad") -> str:
    """Promedios solo sobre los casos en que TODAS las políticas llegaron (comparación pareada)."""
    cases: dict[tuple, dict[str, dict]] = {}
    for r in rows:
        cases.setdefault((r["scenario"], r["seed"], r["trip"]), {})[r["policy"]] = r
    names = list(dict.fromkeys(r["policy"] for r in rows))
    both = [c for c in cases.values() if all(n in c and c[n]["arrived"] for n in names)]
    out = [f"{len(both)} de {len(cases)} casos en que todas llegaron", "",
           "| política | no llegó | " + " | ".join(COLS) + f" | gana/pierde vs {ref} |",
           "|---" * (len(COLS) + 3) + "|"]
    for n in names:
        lost = sum(not c[n]["arrived"] for c in cases.values() if n in c)
        vals = [f"{mean(c[n][k] for c in both):.1f}" if both else "-" for k in COLS]
        duel = "-"
        if ref in names:
            diff = [c[n]["delay_s"] - c[ref]["delay_s"] for c in both]
            duel = f"{sum(d < -0.5 for d in diff)}/{sum(d > 0.5 for d in diff)}"
        out.append(f"| {n} | {lost} | " + " | ".join(vals) + f" | {duel} |")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--scenarios", nargs="+", default=["general125", "general150"], choices=list(SCENARIOS))
    ap.add_argument("--seeds", type=int, nargs="+", default=[4, 5, 6])
    ap.add_argument("--trips", type=int, nargs="+", default=[0, 1, 2, 3])
    ap.add_argument("--policies", nargs="+", default=list(POLICIES), choices=list(POLICIES))
    ap.add_argument("--model", default=None)
    ap.add_argument("--t0", type=float, default=1200)
    ap.add_argument("--csv", default=str(ROOT / "research" / "agente.csv"))
    a = ap.parse_args()

    llm = None
    if any(POLICIES[p][2] == "velum" for p in a.policies):
        llm = VelumPolicy(a.model)
    rows, writer = [], None
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        for scenario in a.scenarios:
            for seed in a.seeds:
                sim, net, router = build(Path(a.data), scenario, seed, a.t0 + 3600)
                sim.run(a.t0)
                trips = default_trips(net, router)
                for t in a.trips:
                    name, o, d = trips[t]
                    corridor = corridor_of(net, router.route(o, d))
                    for p in a.policies:
                        strategy, flush, kind = POLICIES[p]
                        ctl = None
                        if kind:
                            ctl = Controller(llm if kind == "velum" else follow_recommendation)
                        m = measure_strategy(sim, net, router, corridor, o, d, strategy, flush=flush, controller=ctl,
                                             dose=DOSES.get(p))
                        row = {"scenario": scenario, "seed": seed, "trip": name, "policy": p, **m}
                        rows.append(row)
                        if writer is None:
                            writer = csv.DictWriter(fh, fieldnames=list(row))
                            writer.writeheader()
                        writer.writerow(row)
                        fh.flush()
                        print(scenario, seed, name, p, m["delay_s"] if m["arrived"] else "NO LLEGA", flush=True)
    print("\n" + summarize(rows))
    if llm:
        print(f"\nVelum Labs {llm.model}: {llm.decisions} decisiones, {llm.calls} llamadas, {llm.cached} en caché, "
              f"{llm.errors} errores, {llm.changed} se apartan de la recomendación")


if __name__ == "__main__":
    main()
