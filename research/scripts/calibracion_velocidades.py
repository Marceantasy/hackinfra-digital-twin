"""Reproduce la tabla de research/calibracion.md: velocidad simulada en Av. Irarrázaval y en la red por multiplicador de demanda.

Uso:  python research/scripts/calibracion_velocidades.py [--seeds 1 2 3] [--mults 0.25 0.4 0.5 0.6 0.75 1.0]
Velocidad en Irarrázaval = Σ largo / Σ tiempo de los pasos por arcos de Av. Irarrázaval que entran al arco en [t0, t1].
Velocidad de red = Σ distancia / Σ tiempo de los viajes que empiezan y terminan en [t0, t1].
"""
import argparse
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sim.scenario import build_scenario, summary  # noqa: E402


def speeds(mult: float, seed: int, t0: float = 1200, t1: float = 3000, data: str = "data") -> dict:
    sc = build_scenario(data, demand_mult=mult, horizon_s=3600, seed=seed)
    s = sc.sim
    irr = {e for e in s.edges if "Irarr" in sc.net.names.get(e, "")}
    s.run(t1)
    L = T = 0.0
    n = 0
    for v in s.vehicles.values():
        for e, a, b in v.edge_log:
            if e in irr and t0 <= a <= t1 and b > a:
                L += s.edges[e].length_m
                T += b - a
                n += 1
    NL = NT = 0.0
    for v in s.vehicles.values():
        if v.t_end is not None and t0 <= v.t_spawn and v.t_end <= t1:
            NL += sum(s.edges[e].length_m for e in v.route)
            NT += v.t_end - v.t_spawn
    x = summary(s)
    return {"irr_kmh": 3.6 * L / T if T else float("nan"), "n": n, "net_kmh": 3.6 * NL / NT if NT else float("nan"),
            "pending": x["trips_pending"], "forced": len(s.gridlock_releases)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--mults", type=float, nargs="+", default=[0.25, 0.4, 0.5, 0.55, 0.6, 0.75, 1.0])
    a = ap.parse_args()
    print("| Multiplicador | Irarrázaval (km/h) | Red (km/h) | Pendientes a t=3000 s | Entradas forzadas | Semillas |")
    print("|---|---|---|---|---|---|")
    for m in a.mults:
        rs = [speeds(m, s) for s in a.seeds]
        irr = [r["irr_kmh"] for r in rs]
        print(f"| {m:.2f} | {mean(irr):.1f} (rango {min(irr):.1f}–{max(irr):.1f}) | {mean(r['net_kmh'] for r in rs):.1f} | "
              f"{mean(r['pending'] for r in rs):.0f} | {mean(r['forced'] for r in rs):.0f} | {len(rs)} |")


if __name__ == "__main__":
    main()
