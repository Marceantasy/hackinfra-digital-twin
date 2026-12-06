"""¿Le gana la propuesta a un GPS mejor calibrado? Calibra SOLO el A* de la referencia `base_rojo` (la propuesta no cambia).

Uso: python research/scripts/referencia_calibrada.py --sw 0 --margen 0.3 [--seeds 1 ... 9] [--csv salida.csv]
`--sw`: factor de la espera de semáforo en el costo del A* de la referencia (1 = el de siempre, 0 = no se cobra).
`--margen`: fracción mínima de ahorro del A* para dejar la ruta estática (0 = siempre la mejor según el A*).
Tiempo total (T_real) de `vaciado_adaptativo` contra esa referencia; `peor_en` = viajes que tardan >1 s que la referencia.
"""
import argparse, csv, sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from sim import emergency, metrics, sweep  # noqa: E402

_orig = emergency.plan_route


def make_plan(sw: float, margin: float):
    def plan(sim, net, router, origin, dest, strategy):
        if strategy != "base_rojo":
            return _orig(sim, net, router, origin, dest, strategy)
        route = emergency.astar_route(sim, net, origin, dest, signal_wait=sw)
        if route and margin > 0:
            fixed = router.route(origin, dest)
            if fixed and fixed != route:
                c_f = sum(emergency.dynamic_cost(sim, e, sw) for e in fixed)
                c_n = sum(emergency.dynamic_cost(sim, e, sw) for e in route)
                if c_n > (1 - margin) * c_f:
                    route = fixed
        if not route:
            raise emergency.TripError(f"No hay ruta entre {origin} y {dest}")
        return route
    return plan


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sw", type=float, default=1.0)
    ap.add_argument("--margen", type=float, default=0.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 10)))
    ap.add_argument("--demands", type=float, nargs="+", default=[0.5, 1.0, 1.5])
    ap.add_argument("--csv", default=None)
    a = ap.parse_args()
    plan = make_plan(a.sw, a.margen)
    emergency.plan_route = plan; metrics.plan_route = plan
    rows = sweep.run_sweep(ROOT / "data", a.demands, a.seeds, 1200, ["base_rojo", "vaciado_adaptativo"])
    assert all(r["arrived"] for r in rows)
    key = lambda r: (r["demand_mult"], r["seed"], r["trip"])
    ref = {key(r): r for r in rows if r["strategy"] == "base_rojo"}
    out = []
    for d in a.demands:
        rs = [r for r in rows if r["strategy"] == "vaciado_adaptativo" and r["demand_mult"] == d]
        t = [r["t_real_s"] for r in rs]; b = [ref[key(r)]["t_real_s"] for r in rs]
        out.append({"sw": a.sw, "margen": a.margen, "demanda": d, "n": len(rs), "referencia_s": round(mean(b), 1),
                    "propuesta_s": round(mean(t), 1), "ganancia_s": round(mean(t) - mean(b), 1),
                    "ganancia_pct": round(100 * (mean(t) - mean(b)) / mean(b), 1), "peor_en": sum(x > y + 1 for x, y in zip(t, b)),
                    "max_ref_s": round(max(b), 1), "max_prop_s": round(max(t), 1)})
        print(out[-1], flush=True)
    path = a.csv or str(ROOT / "research" / f"referencia-calibrada-sw{a.sw:g}-m{a.margen:g}.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)


if __name__ == "__main__":
    main()
