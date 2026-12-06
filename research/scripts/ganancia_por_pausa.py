"""Reproduce la tabla de ganancia según la pausa de cruce en rojo (docs/cifras.md, decisión 0028).

Uso:  python research/scripts/ganancia_por_pausa.py [--pausas 4 8 15] [--demands 0.5 1.0 1.5] [--seeds 1 2 3]
Escribe research/ganancia-por-pausa.csv: por pausa y demanda, demora media de `base_rojo` y de `anticipada_ruteo`
(12 corridas por celda: semillas × 4 trayectos, mismo estado de tráfico) y la ganancia (negativa = mejora).
La pausa (`emergency.STRATEGY_RED_RUN["base_rojo"]`) es un SUPUESTO sin fuente; `anticipada_ruteo` no depende de ella.
"""
import argparse
import csv
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from sim import emergency, sweep  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pausas", type=float, nargs="+", default=[4.0, 8.0, 15.0])
    ap.add_argument("--demands", type=float, nargs="+", default=[0.5, 1.0, 1.5])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--t0", type=float, default=1200)
    ap.add_argument("--csv", default=str(ROOT / "research" / "ganancia-por-pausa.csv"))
    args = ap.parse_args()
    out = []
    for pausa in args.pausas:
        emergency.STRATEGY_RED_RUN["base_rojo"] = pausa
        rows = sweep.run_sweep(ROOT / "data", args.demands, args.seeds, args.t0, ["base_rojo", "anticipada_ruteo"])
        for d in args.demands:
            a = [r for r in rows if r["demand_mult"] == d and r["strategy"] == "base_rojo"]
            b = [r for r in rows if r["demand_mult"] == d and r["strategy"] == "anticipada_ruteo"]
            assert all(r["arrived"] for r in a + b), "alguna emergencia no llegó"
            ref, ant = mean(r["delay_s"] for r in a), mean(r["delay_s"] for r in b)
            out.append({"pausa_s": pausa, "demanda": d, "n": len(a), "base_rojo_s": round(ref, 1),
                        "anticipada_ruteo_s": round(ant, 1), "ganancia_s": round(ant - ref, 1),
                        "ganancia_pct": round(100 * (ant - ref) / ref, 1)})
            print(out[-1], flush=True)
    with open(args.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"→ {args.csv}")


if __name__ == "__main__":
    main()
