"""Reproduce la tabla de ganancia según la pausa de cruce en rojo (docs/cifras.md, decisión 0028).

Uso:  python research/scripts/ganancia_por_pausa.py [--pausas 4 8 15] [--demands 0.5 1.0 1.5] [--seeds 1 2 3]
Escribe research/ganancia-por-pausa.csv: por pausa y demanda, demora media de `base_rojo` y de `vaciado_adaptativo`
(12 corridas por celda: semillas × 4 trayectos, mismo estado de tráfico) y la ganancia (negativa = mejora), en DOS medidas:
- demora = T_real − T_libre de la PROPIA ruta (la la propuesta elige rutas más largas, con más T_libre, así que su demora sale baja);
- tiempo total de viaje (T_real), la medida que importa a quien espera la ambulancia. `peor_en` = viajes donde llega más tarde.
La pausa (`emergency.STRATEGY_RED_RUN["base_rojo"]`) es un SUPUESTO sin fuente; `vaciado_adaptativo` no depende de ella.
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
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 10)))
    ap.add_argument("--t0", type=float, default=1200)
    ap.add_argument("--csv", default=str(ROOT / "research" / "ganancia-por-pausa.csv"))
    args = ap.parse_args()
    out = []
    for pausa in args.pausas:
        emergency.STRATEGY_RED_RUN["base_rojo"] = pausa
        rows = sweep.run_sweep(ROOT / "data", args.demands, args.seeds, args.t0, ["base_rojo", "vaciado_adaptativo"])
        for d in args.demands:
            a = [r for r in rows if r["demand_mult"] == d and r["strategy"] == "base_rojo"]
            b = [r for r in rows if r["demand_mult"] == d and r["strategy"] == "vaciado_adaptativo"]
            assert all(r["arrived"] for r in a + b), "alguna emergencia no llegó"
            ref, ant = mean(r["delay_s"] for r in a), mean(r["delay_s"] for r in b)
            tref, tant = mean(r["t_real_s"] for r in a), mean(r["t_real_s"] for r in b)
            key = lambda r: (r["seed"], r["trip"])
            tr = {key(r): r["t_real_s"] for r in a}
            peor = sum(r["t_real_s"] > tr[key(r)] + 1 for r in b)
            out.append({"pausa_s": pausa, "demanda": d, "n": len(a),
                        "base_rojo_demora_s": round(ref, 1), "propuesta_demora_s": round(ant, 1),
                        "ganancia_demora_s": round(ant - ref, 1),
                        "base_rojo_total_s": round(tref, 1), "propuesta_total_s": round(tant, 1),
                        "ganancia_total_s": round(tant - tref, 1), "ganancia_total_pct": round(100 * (tant - tref) / tref, 1),
                        "peor_en": peor})
            print(out[-1], flush=True)
    with open(args.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"→ {args.csv}")


if __name__ == "__main__":
    main()
