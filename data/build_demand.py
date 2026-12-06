"""Genera la demanda OD sintética y los semáforos con Webster a partir de network.geojson.

Uso:  python data/build_demand.py [--data data] [--total 5200] [--seed 42]
Escribe demand.csv, demand_profile.json y signals.json (contrato 0006) en la carpeta --data.
Ningún volumen está medido: todo es SUPUESTO hasta calibrar (research/calibracion.md).
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sim.demand import Router  # noqa: E402
from sim.network import Network, _movements, bearing_deg, load_network  # noqa: E402

TOTAL_VEH_H = 5200.0  # calibrado: con esto Av. Irarrázaval va a ~21 km/h en punta (observado 17–20 km/h, research/calibracion.md)
BOUNDARY_FRACTION = 0.08  # franja exterior del área donde entran y salen viajes
THROUGH_SHARE = 0.75  # SUPUESTO: parte de los puntos de origen/destino que es de paso (borde)
OD_PAIRS = 300
MIN_TRIP_S = 45.0  # tiempo libre mínimo de un viaje (descarta saltos de una cuadra)

SAT_FLOW_VEH_H_LANE = 1800.0  # coherente con el headway de 2 s del motor
LOST_S = 5.0  # todo rojo por fase, igual que sim/network.py
CYCLE_MIN_S, CYCLE_MAX_S = 40.0, 120.0
GREEN_MIN_S = 10.0
Y_MAX = 0.90

PROFILE = {  # SUPUESTO: multiplicador por bloque de 15 min
    "punta": [0.8, 0.95, 1.0, 0.9],
    "valle": [0.45, 0.5, 0.5, 0.45],
    "bin_minutes": 15,
}


def node_weights(net: Network) -> dict[str, float]:
    """Peso de cada nodo como origen/destino: la jerarquía (pistas²) de sus calles."""
    return {n: max((net.edges[e].lanes ** 2 for e in net.out_edges.get(n, []) + net.in_edges.get(n, [])), default=0)
            for n in net.node_xy}


def boundary_nodes(net: Network) -> set[str]:
    lons = [x for x, _ in net.node_xy.values()]
    lats = [y for _, y in net.node_xy.values()]
    dx = (max(lons) - min(lons)) * BOUNDARY_FRACTION
    dy = (max(lats) - min(lats)) * BOUNDARY_FRACTION
    return {n for n, (x, y) in net.node_xy.items()
            if x <= min(lons) + dx or x >= max(lons) - dx or y <= min(lats) + dy or y >= max(lats) - dy}


def build_od(net: Network, router: Router, total: float, seed: int, pairs: int = OD_PAIRS) -> dict:
    """{(origen, destino): veh/h}. Se sortean pares según el peso de sus extremos."""
    rng = random.Random(seed)
    weights = node_weights(net)
    edge = sorted(boundary_nodes(net))
    inner = sorted(set(net.node_xy) - set(edge))

    def pick() -> str:
        pool = edge if (rng.random() < THROUGH_SHARE and edge) or not inner else inner
        return rng.choices(pool, weights=[weights[n] for n in pool])[0]

    od: dict[tuple[str, str], int] = defaultdict(int)
    for _ in range(pairs * 50):
        if len(od) >= pairs:
            break
        o, d = pick(), pick()
        route = router.route(o, d) if o != d else None
        if route and sum(net.edges[e].free_time_s for e in route) >= MIN_TRIP_S:
            od[(o, d)] += 1
    if not od:  # red muy chica (mock): todos los pares
        od = {(o, d): 1 for o in net.node_xy for d in net.node_xy if o != d and router.route(o, d)}
    share = total / sum(od.values())
    return {pair: round(n * share, 1) for pair, n in od.items()}


def edge_volumes(router: Router, od: dict) -> dict[str, float]:
    volumes: dict[str, float] = defaultdict(float)
    for (o, d), q in od.items():
        for e in router.route(o, d) or []:
            volumes[e] += q
    return volumes


def axis_groups(net: Network, node: str) -> list[list[str]]:
    """Accesos agrupados por eje O-P y N-S (mismo criterio que sim/network.py)."""
    ns, ew = [], []
    for a in net.in_edges.get(node, []):
        coords = net.geometry[a]
        b = bearing_deg(coords[-2], coords[-1]) % 180
        (ew if 45 <= b < 135 else ns).append(a)
    return [g for g in (ew, ns) if g]


def webster(ratios: list[float]) -> tuple[float, list[float]]:
    """(ciclo, verdes) con C0 = (1,5L+5)/(1−Y) y g_i = (C−L)·y_i/Y."""
    lost = LOST_S * len(ratios)
    total = sum(ratios)
    y = min(total, Y_MAX)
    cycle = min(CYCLE_MAX_S, max(CYCLE_MIN_S, (1.5 * lost + 5) / (1 - y)))
    usable = cycle - lost
    shares = [r / total if total else 1 / len(ratios) for r in ratios]
    greens = [max(GREEN_MIN_S, usable * s) for s in shares]
    greens = [round(g, 1) for g in greens]
    return round(sum(greens) + lost, 1), greens


def build_signals(net: Network, volumes: dict[str, float]) -> dict:
    signals = {}
    for node in sorted(net.signal_nodes):
        groups = axis_groups(net, node)
        if not groups:
            continue
        ratios = [max(volumes.get(a, 0.0) / (SAT_FLOW_VEH_H_LANE * net.edges[a].lanes) for a in g) for g in groups]
        moves = [sorted(map(list, _movements(net, g, node))) for g in groups]
        if len(groups) == 1:  # SUPUESTO: semáforo peatonal; el verde vehicular es 70 % del tiempo útil
            moves.append([])
            ratios = [0.7, 0.3]
        cycle, greens = webster(ratios)
        phases = []
        for green, movements in zip(greens, moves):
            phases += [{"green_s": green, "movements": movements}, {"green_s": LOST_S, "movements": []}]
        signals[node] = {"cycle_s": cycle, "offset_s": 0, "phases": phases}
    return signals


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--total", type=float, default=TOTAL_VEH_H)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    net = load_network(args.data / "network.geojson")
    router = Router(net)
    od = build_od(net, router, args.total, args.seed)
    with open(args.data / "demand.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["origin_node", "dest_node", "veh_per_h"])
        writer.writerows((o, d, q) for (o, d), q in sorted(od.items()))
    (args.data / "demand_profile.json").write_text(json.dumps(PROFILE), encoding="utf-8")
    signals = build_signals(net, edge_volumes(router, od))
    (args.data / "signals.json").write_text(json.dumps(signals), encoding="utf-8")
    print(f"{len(od)} pares OD, {round(sum(od.values()))} veh/h, {len(signals)} semáforos en {args.data}")


if __name__ == "__main__":
    main()
