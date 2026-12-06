"""Calibración del A* de la `anticipada_ruteo`: tiempo total de viaje (T_real) contra `base_rojo`, mismo tráfico.

Variantes: actual · A (sin espera de semáforo en el costo, porque hay prioridad) · B (margen para dejar la ruta corta)
· A+B. Uso: python research/scripts/calibrar_astar.py [--margen 0.15] [--demands ...] [--seeds ...]
Escribe research/calibrar-astar.csv. `peor_en` = viajes que tardan más de 1 s que `base_rojo`.
"""
import argparse, csv, sys
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from sim import emergency, sweep  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--margen", type=float, nargs="+", default=[0.15])
    ap.add_argument("--demands", type=float, nargs="+", default=[0.5, 1.0, 1.5])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--t0", type=float, default=1200)
    ap.add_argument("--csv", default=str(ROOT / "research" / "calibrar-astar.csv"))
    a = ap.parse_args()
    variants = [("actual", 1.0, 0.0), ("A: sin espera de semáforo", 0.0, 0.0)]
    variants += [(f"B: margen {m:.0%}", 1.0, m) for m in a.margen]
    variants += [(f"A+B: margen {m:.0%}", 0.0, m) for m in a.margen]
    key = lambda r: (r["demand_mult"], r["seed"], r["trip"])
    ref = {key(r): r for r in sweep.run_sweep(ROOT / "data", a.demands, a.seeds, a.t0, ["base_rojo"])}
    out = []
    for name, sw, m in variants:
        emergency.SIGNAL_WAIT_PRIORITY, emergency.ASTAR_MARGIN = sw, m
        rows = sweep.run_sweep(ROOT / "data", a.demands, a.seeds, a.t0, ["anticipada_ruteo"])
        assert all(r["arrived"] for r in rows)
        for d in a.demands:
            rs = [r for r in rows if r["demand_mult"] == d]
            t = [r["t_real_s"] for r in rs]; tr = [ref[key(r)]["t_real_s"] for r in rs]
            out.append({"variante": name, "demanda": d, "n": len(rs), "base_rojo_total_s": round(mean(tr), 1),
                        "total_s": round(mean(t), 1), "ganancia_s": round(mean(t) - mean(tr), 1),
                        "mediana_s": round(median(t), 1), "mediana_base_rojo_s": round(median(tr), 1),
                        "peor_en": sum(x > y + 1 for x, y in zip(t, tr)), "max_s": round(max(t), 1)})
            print(out[-1], flush=True)
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print("→", a.csv)


if __name__ == "__main__":
    main()
