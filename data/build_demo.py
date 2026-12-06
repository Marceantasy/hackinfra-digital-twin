"""Recorte de la demo: Av. Irarrázaval entre Campos de Deportes y Suecia, con un semáforo por cruce.

Uso:  python data/build_demo.py [--src data] [--out data/demo] [--total 2400] [--cluster-m 35]

1. Recorta data/network.geojson al rectángulo de la demo y conserva la mayor componente
   (débilmente) conexa; la demanda solo usa pares origen-destino que tienen ruta.
2. SUPUESTO (pedido del equipo): **todo cruce tiene semáforo** y no hay dos semáforos seguidos muy cerca.
   OSM parte las avenidas con bandejón en varios nodos a 10–15 m entre sí; los nodos de cruce a menos de
   `--cluster-m` metros se agrupan en **un solo cruce con un solo controlador**: todos sus nodos comparten
   ciclo y reparto de verdes (Webster sobre el acceso más cargado de cada eje) y cambian de fase a la vez.
   Pares y ceda el paso del recorte pasan a semáforo; los nodos que no son cruce quedan sin control.
3. Demanda OD sintética y semáforos con las funciones de data/build_demand.py (todo SUPUESTO).

Escribe network.geojson, demand.csv, demand_profile.json, signals.json y frames.jsonl (respaldo para el
frontend sin API: 3 min de simulación cada 2 s, desde el minuto 10) en --out.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "data"))

from build_demand import (  # noqa: E402
    LOST_S, PROFILE, SAT_FLOW_VEH_H_LANE, build_od, edge_volumes, webster,
)
from sim.demand import Router  # noqa: E402
from sim.frames import build_frame  # noqa: E402
from sim.scenario import build_scenario  # noqa: E402
from sim.network import _movements, bearing_deg, load_network  # noqa: E402

# Rectángulo de la demo [lon_min, lat_min, lon_max, lat_max]: Irarrázaval de Campos de Deportes (-70.609)
# a Suecia (-70.600), con ~200 m de transversales a cada lado.
BBOX = (-70.6105, -33.4565, -70.5985, -33.4518)
CLUSTER_M = 35.0  # SUPUESTO: nodos de cruce a menos de esto son el mismo cruce
TOTAL_VEH_H = 4000.0  # SUPUESTO: viajes/h en hora punta dentro del recorte. Con 100 % fluye con algo de
#   congestión (~90 % de los viajes completados a los 30 min); con 150 % se satura. Sin calibrar.
WARMUP_S = 600.0  # los frames de respaldo parten con la red ya cargada
FRAMES_S, FRAME_EVERY_S = 180.0, 2.0


def dist_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111_320


def crop(geojson: dict, bbox: tuple[float, float, float, float]) -> tuple[list[dict], dict[str, tuple[float, float]]]:
    """Arcos con ambos extremos dentro del rectángulo, reducidos a la mayor componente conexa."""
    xy = {f["properties"]["node_id"]: tuple(f["geometry"]["coordinates"])
          for f in geojson["features"] if f["geometry"]["type"] == "Point"}
    inside = {n for n, (x, y) in xy.items() if bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]}
    edges = [f for f in geojson["features"] if f["geometry"]["type"] == "LineString"
             and f["properties"]["u"] in inside and f["properties"]["v"] in inside]
    g = nx.DiGraph((f["properties"]["u"], f["properties"]["v"]) for f in edges)
    keep = max(nx.weakly_connected_components(g), key=len)
    edges = [f for f in edges if f["properties"]["u"] in keep and f["properties"]["v"] in keep]
    return edges, {n: xy[n] for n in keep}


def cluster_crossings(edges: list[dict], xy: dict[str, tuple[float, float]], radius_m: float) -> list[list[str]]:
    """Cruces = nodos con 3 o más vecinos. Se unen (enlace simple) los que están a menos de radius_m."""
    neighbors: dict[str, set[str]] = defaultdict(set)
    for f in edges:
        u, v = f["properties"]["u"], f["properties"]["v"]
        neighbors[u].add(v)
        neighbors[v].add(u)
    crossings = sorted(n for n, s in neighbors.items() if len(s) >= 3)

    parent = {n: n for n in crossings}

    def find(n: str) -> str:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for i, a in enumerate(crossings):
        for b in crossings[i + 1:]:
            if dist_m(xy[a], xy[b]) < radius_m:
                parent[find(a)] = find(b)
    groups: dict[str, list[str]] = defaultdict(list)
    for n in crossings:
        groups[find(n)].append(n)
    return sorted(groups.values(), key=lambda g: (xy[g[0]][0], xy[g[0]][1]))


def axis_of(net, node: str) -> dict[str, list[str]]:
    """{'ew': [...], 'ns': [...]} con los accesos del nodo (mismo criterio que build_demand.axis_groups)."""
    out = {"ew": [], "ns": []}
    for a in net.in_edges.get(node, []):
        coords = net.geometry[a]
        b = bearing_deg(coords[-2], coords[-1]) % 180
        out["ew" if 45 <= b < 135 else "ns"].append(a)
    return out


def cluster_signals(net, clusters: list[list[str]], volumes: dict[str, float]) -> dict:
    """Un controlador por cruce: mismo ciclo y verdes para todos sus nodos; cada nodo con sus movimientos.

    Los arcos internos del cruce (entre dos nodos del mismo grupo, p. ej. el tramo de ~10 m entre las
    calzadas de una avenida con bandejón) tienen paso en todas las fases: quien ya entró al cruce lo
    despeja. Sin esto, los que doblan a la izquierda llenan la "caja" esperando la otra fase y la bloquean.
    """
    signals = {}
    for members in clusters:
        group = set(members)
        axes = {}
        internal = {}
        for m in members:
            if not net.in_edges.get(m):
                continue
            ax = axis_of(net, m)
            internal[m] = [e for e in net.in_edges[m] if net.edges[e].u in group]
            axes[m] = {a: [e for e in ax[a] if e not in internal[m]] for a in ax}
        if not axes:
            continue
        present = [a for a in ("ew", "ns") if any(ax[a] for ax in axes.values())] or ["ew"]
        ratios = [max((volumes.get(e, 0.0) / (SAT_FLOW_VEH_H_LANE * net.edges[e].lanes)
                       for ax in axes.values() for e in ax[a]), default=0.0) for a in present]
        pedestrian = len(present) == 1
        if pedestrian:  # SUPUESTO como en build_demand: verde vehicular 70 % + fase peatonal
            ratios = [0.7, 0.3]
        cycle, greens = webster(ratios)
        for m, ax in axes.items():
            clearing = _movements(net, internal[m], m) if internal[m] else set()
            moves = [_movements(net, ax[a], m) if ax[a] else set() for a in present]
            if pedestrian:
                moves.append(set())
            phases = []
            for green, movements in zip(greens, moves):
                phases += [{"green_s": green, "movements": sorted(map(list, movements | clearing))},
                           {"green_s": LOST_S, "movements": sorted(map(list, clearing))}]
            signals[m] = {"cycle_s": cycle, "offset_s": 0, "phases": phases}
    return signals


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=ROOT / "data")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "demo")
    ap.add_argument("--total", type=float, default=TOTAL_VEH_H)
    ap.add_argument("--cluster-m", type=float, default=CLUSTER_M)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    src = json.loads((args.src / "network.geojson").read_text(encoding="utf-8"))
    edges, xy = crop(src, BBOX)
    clusters = cluster_crossings(edges, xy, args.cluster_m)
    signal_nodes = {n for c in clusters for n in c}
    points = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": list(xy[n])},
               "properties": {"node_id": n, "control": "signal" if n in signal_nodes else "none"}}
              for n in sorted(xy)]
    (args.out / "network.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": points + edges}, ensure_ascii=False), encoding="utf-8")

    net = load_network(args.out / "network.geojson")
    router = Router(net)
    od = build_od(net, router, args.total, args.seed)
    with open(args.out / "demand.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["origin_node", "dest_node", "veh_per_h"])
        w.writerows((o, d, q) for (o, d), q in sorted(od.items()))
    (args.out / "demand_profile.json").write_text(json.dumps(PROFILE), encoding="utf-8")
    signals = cluster_signals(net, clusters, edge_volumes(router, od))
    (args.out / "signals.json").write_text(json.dumps(signals), encoding="utf-8")

    # Respaldo precalculado para el modo sin API del frontend (decisión 0006).
    sc = build_scenario(args.out, 1.0, "punta", args.seed, horizon_s=WARMUP_S + FRAMES_S)
    sc.sim.run(WARMUP_S)
    with open(args.out / "frames.jsonl", "w", encoding="utf-8") as fh:
        t = WARMUP_S
        while t < WARMUP_S + FRAMES_S:
            t += FRAME_EVERY_S
            sc.sim.run(t)
            fh.write(json.dumps(build_frame(sc.sim, sc.net), separators=(",", ":")) + "\n")

    multi = sum(1 for c in clusters if len(c) > 1)
    print(f"recorte: {len(edges)} arcos, {len(xy)} nodos | {len(clusters)} cruces con semáforo "
          f"({len(signal_nodes)} nodos; {multi} cruces agrupan 2+ nodos) | {len(od)} pares OD, "
          f"{round(sum(od.values()))} veh/h → {args.out}")


if __name__ == "__main__":
    main()
