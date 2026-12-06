"""Barrido demanda × semilla × trayecto × estrategia (Fase 4) → CSV + resumen en markdown.

Para cada demanda y semilla: se arma el escenario, se calienta la red hasta `--t0` y, desde ESE MISMO
estado, se corre cada estrategia para cada trayecto de emergencia (decisiones 0002 y 0010).

Uso:
    python -m sim.sweep --data data --demands 0.5 1 1.5 --seeds 1 2 3 \
        --csv research/comparacion.csv --md research/resultados-comparacion.md
"""
from __future__ import annotations

import argparse
import csv
import random
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean

import networkx as nx

from sim import emergency
from sim.metrics import corridor_of, measure_strategy
from sim.network import Network
from sim.scenario import ROOT, build_scenario


def corridor_endpoints(net: Network, name_key: str = "Irarr") -> list[tuple[str, str, str]]:
    """Extremos de la cadena continua más larga de arcos cuyo nombre contiene `name_key`, en cada sentido.
    Así el trayecto sigue la avenida aunque sus arcos no formen una sola línea (PR #14, observación del critic)."""
    g = nx.DiGraph()
    for e in net.edges.values():
        if name_key in net.names.get(e.id, ""):
            g.add_edge(e.u, e.v, w=e.length_m)
    best = {"O→P": (0.0, None, None), "P→O": (0.0, None, None)}
    for src in sorted(g.nodes):
        for dst, length in nx.single_source_dijkstra_path_length(g, src, weight="w").items():
            sense = "O→P" if net.node_xy[dst][0] > net.node_xy[src][0] else "P→O"
            if length > best[sense][0]:
                best[sense] = (length, src, dst)
    return [(sense, o, d) for sense, (_, o, d) in best.items() if o is not None]


def route_share(net: Network, route: list[str], name_key: str) -> float:
    total = sum(net.edges[e].length_m for e in route)
    on = sum(net.edges[e].length_m for e in route if name_key in net.names.get(e, ""))
    return round(100 * on / total, 1) if total else 0.0


def default_trips(net: Network, router, n_random: int = 2, seed: int = 0,
                  name_key: str = "Irarr", label: str = "Irarrázaval") -> list[tuple[str, str, str]]:
    """La avenida de punta a punta en ambos sentidos (si existe) + trayectos aleatorios largos, fijos y sin repetir."""
    trips = [(f"{label} {sense}", o, d) for sense, o, d in corridor_endpoints(net, name_key) if router.route(o, d)]
    seen = {(o, d) for _, o, d in trips}
    rng = random.Random(seed)
    nodes = sorted(net.node_xy)
    target, tries, k = len(trips) + n_random, 0, 0
    while len(trips) < target and tries < 5000:
        tries += 1
        o, d = rng.sample(nodes, 2)
        if (o, d) in seen:
            continue
        r = router.route(o, d)
        if r and sum(net.edges[e].length_m for e in r) > 1000:
            k += 1
            seen.add((o, d))
            trips.append((f"aleatorio {k}", o, d))
    return trips


def run_sweep(data_dir: Path, demands: list[float], seeds: list[int], t0: float, strategies: list[str],
              vehicle_type: str = "ambulancia", period: str = "punta") -> list[dict]:
    rows = []
    for mult in demands:
        for seed in seeds:
            sc = build_scenario(data_dir, demand_mult=mult, period=period, seed=seed, horizon_s=t0 + 3600)
            sc.sim.run(t0)
            for name, o, d in default_trips(sc.net, sc.router):
                base_route = sc.router.route(o, d)
                corridor = corridor_of(sc.net, base_route)
                share = route_share(sc.net, base_route, "Irarr")
                for st in strategies:
                    r = measure_strategy(sc.sim, sc.net, sc.router, corridor, o, d, st, vehicle_type)
                    rows.append({"demand_mult": mult, "seed": seed, "trip": name,
                                 "base_route_on_irarrazaval_pct": share, **r})
    return rows


def _pct(new: float, old: float) -> float | None:
    return None if not old else round(100 * (new - old) / old, 1)


def summarize(rows: list[dict]) -> tuple[list[dict], dict]:
    """Promedios por demanda × estrategia y deltas pareados contra `base` (mismo estado, mismo trayecto)."""
    base = {(r["demand_mult"], r["seed"], r["trip"]): r for r in rows if r["strategy"] == "base"}
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r["demand_mult"], r["strategy"])].append(r)
    out = []
    for (mult, st), rs in sorted(groups.items()):
        b = [base[(r["demand_mult"], r["seed"], r["trip"])] for r in rs]
        arrived = [r for r in rs if r["arrived"]]
        both = [(r, x) for r, x in zip(rs, b) if r["arrived"] and x["arrived"]]  # demora pareada: ambas llegaron
        out.append({
            "demand_mult": mult, "strategy": st, "n": len(rs), "not_arrived": len(rs) - len(arrived),
            "delay_s": round(mean(r["delay_s"] for r in arrived), 1) if arrived else None,
            "delay_vs_base_s": round(mean(r["delay_s"] - x["delay_s"] for r, x in both), 1) if both else None,
            "bg_total_delay_vs_base_pct": _pct(sum(r["bg_total_delay_s"] for r in rs), sum(x["bg_total_delay_s"] for x in b)),
            "bg_pending_vs_base": round(mean(r["bg_trips_pending"] - x["bg_trips_pending"] for r, x in zip(rs, b)), 1),
            "cross_queue_mean": round(mean(r["cross_queue_mean"] for r in rs), 2),
            "cross_queue_vs_base_pct": _pct(sum(r["cross_queue_mean"] for r in rs), sum(x["cross_queue_mean"] for x in b)),
            "cross_queue_max_vs_base": round(mean(r["cross_queue_max"] - x["cross_queue_max"] for r, x in zip(rs, b)), 1),
            "gridlock_releases": round(mean(r["gridlock_releases"] for r in rs), 1),
        })
    meta = {"runs": len(rows), "not_arrived": sum(1 for r in rows if not r["arrived"]),
            "trip_share": {r["trip"]: r.get("base_route_on_irarrazaval_pct") for r in rows}}
    return out, meta


def to_markdown(summary: list[dict], meta: dict, args: argparse.Namespace, secs: float) -> str:
    def f(x, suf=""):
        return "—" if x is None else f"{x:+g}{suf}" if isinstance(x, (int, float)) and suf else f"{x}"
    lines = [
        "# Resultados: comparación de estrategias (barrido)",
        "",
        f"Generado con `python -m sim.sweep --data {args.data} --demands {' '.join(map(str, args.demands))} "
        f"--seeds {' '.join(map(str, args.seeds))} --t0 {args.t0:g}` ({meta['runs']} corridas, {secs:.0f} s de cómputo).",
        "",
        "Cada fila promedia trayectos de emergencia (Av. Irarrázaval en ambos sentidos + trayectos aleatorios largos) "
        "× semillas. Los deltas son **pareados contra `base`**: misma demanda, misma semilla, mismo trayecto y "
        "mismo estado de tráfico. Ventana de medición: 900 s desde que sale la emergencia. "
        "Transversales = accesos que llegan a los cruces de la ruta base sin ser parte de ella.",
        "",
        "**Cómo se calcula cada columna:**",
        "- *Demora emergencia*: promedio de las que llegaron (puede no ser comparable entre filas si llegaron conjuntos distintos).",
        "- *Δ vs base* (emergencia): **media de las diferencias pareadas**, solo en los pares donde llegaron ambas; "
        "las corridas en que alguna no llegó quedan fuera y se cuentan en *No llegaron*. Es la cifra a citar.",
        "- *Δ demora fondo* y *Δ cola transversales* (%): **cociente de sumas** (Σ estrategia / Σ base − 1) sobre todas las corridas del grupo.",
        "- *Δ pendientes fondo* y *Δ cola máx. transversales*: media de las diferencias pareadas.",
        "",
        "| Demanda | Estrategia | No llegaron (de n) | Demora emergencia | Δ vs base | Δ demora fondo | Δ pendientes fondo | Cola media transversales | Δ cola transversales | Δ cola máx. transversales | Entradas forzadas |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in summary:
        lines.append(
            f"| {int(s['demand_mult'] * 100)} % | {s['strategy']} | {s['not_arrived']} de {s['n']} | {f(s['delay_s'])} s | {f(s['delay_vs_base_s'], ' s')} | "
            f"{f(s['bg_total_delay_vs_base_pct'], ' %')} | {f(s['bg_pending_vs_base'], '')} | {s['cross_queue_mean']} veh | "
            f"{f(s['cross_queue_vs_base_pct'], ' %')} | {f(s['cross_queue_max_vs_base'], ' veh')} | {s['gridlock_releases']} |")
    lines += ["", f"Emergencias que no llegaron en {emergency.MAX_TRIP_S:.0f} s: {meta['not_arrived']}.",
              "", "Trayectos (ruta base, % del largo sobre Av. Irarrázaval): "
              + ", ".join(f"{k} {v} %" for k, v in meta.get("trip_share", {}).items()) + ".",
              "", "Las entradas forzadas son del anti-bloqueo (PR #11) y son una limitación del modelo.", ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--demands", type=float, nargs="+", default=[0.5, 1.0, 1.5])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--t0", type=float, default=1200, help="calentamiento antes de lanzar la emergencia (s)")
    ap.add_argument("--strategies", nargs="+", default=list(emergency.STRATEGIES_READY))
    ap.add_argument("--vehicle", default="ambulancia", choices=list(emergency.VEHICLE_TYPES))
    ap.add_argument("--csv", default=str(ROOT / "research" / "comparacion.csv"))
    ap.add_argument("--md", default=str(ROOT / "research" / "resultados-comparacion.md"))
    a = ap.parse_args()

    t = time.perf_counter()
    rows = run_sweep(Path(a.data), a.demands, a.seeds, a.t0, a.strategies, a.vehicle)
    secs = time.perf_counter() - t
    if not rows:
        raise SystemExit("No hubo trayectos de emergencia (¿red sin Av. Irarrázaval y sin rutas de más de 1 km?)")
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary, meta = summarize(rows)
    Path(a.md).write_text(to_markdown(summary, meta, a, secs), encoding="utf-8")
    print(f"{len(rows)} corridas en {secs:.0f} s → {a.csv}, {a.md}")


if __name__ == "__main__":
    main()
