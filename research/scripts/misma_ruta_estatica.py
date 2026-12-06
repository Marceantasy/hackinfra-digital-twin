"""Aporte del verde por sí solo: `base_rojo` con la ruta ESTÁTICA (la más corta) contra `vaciado_adaptativo`, ambos por la misma ruta.

Uso: python research/scripts/misma_ruta_estatica.py [--seeds 1 ... 9]. `base_rojo` aquí NO es el GPS con tráfico: se le quita de `SMART_ROUTE`
para que use la ruta estática, igual que `vaciado_adaptativo` y `prioridad`. Tiempo total (T_real), 36 viajes por demanda con 9 semillas.
"""
import argparse, csv, sys
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from sim import emergency, sweep  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 10)))
    ap.add_argument("--demands", type=float, nargs="+", default=[0.5, 1.0, 1.5])
    ap.add_argument("--csv", default=str(ROOT / "research" / "misma-ruta-estatica.csv"))
    a = ap.parse_args()
    emergency.SMART_ROUTE = tuple(s for s in emergency.SMART_ROUTE if s != "base_rojo")  # base_rojo por la ruta estática
    strats = ["base_rojo", "prioridad", "vaciado_adaptativo"]
    rows = sweep.run_sweep(ROOT / "data", a.demands, a.seeds, 1200, strats)
    assert all(r["arrived"] for r in rows)
    key = lambda r: (r["demand_mult"], r["seed"], r["trip"])
    ref = {key(r): r for r in rows if r["strategy"] == "base_rojo"}
    out = []
    for d in a.demands:
        for s in strats:
            rs = [r for r in rows if r["strategy"] == s and r["demand_mult"] == d]
            t = [r["t_real_s"] for r in rs]; b = [ref[key(r)]["t_real_s"] for r in rs]
            out.append({"demanda": d, "estrategia": s, "n": len(rs), "total_s": round(mean(t), 1), "mediana_s": round(median(t), 1),
                        "ganancia_s": round(mean(t) - mean(b), 1), "peor_en": sum(x > y + 1 for x, y in zip(t, b)), "max_s": round(max(t), 1)})
            print(out[-1], flush=True)
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)


if __name__ == "__main__":
    main()
