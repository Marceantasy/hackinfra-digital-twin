"""Tráfico de fondo desde la matriz OD (decisión 0004).

- `demand.csv`: origin_node,dest_node,veh_per_h
- `demand_profile.json`: {"punta": [...], "valle": [...], "bin_minutes": 15}; multiplicadores por bloque.
- Llegadas de Poisson por par OD usando `sim.rng` (determinista y copiable, decisión 0010).
- Ruta = camino más corto por tiempo libre (networkx), cacheada por par OD.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import networkx as nx

from sim.engine import Simulation
from sim.network import Network


@dataclass
class ODPair:
    origin: str
    dest: str
    veh_per_h: float


def load_demand(path: str | Path) -> list[ODPair]:
    with open(path, newline="", encoding="utf-8") as fh:
        return [ODPair(str(r["origin_node"]), str(r["dest_node"]), float(r["veh_per_h"])) for r in csv.DictReader(fh)]


def load_profile(path: str | Path | None, period: str) -> tuple[list[float], float]:
    if not path or not Path(path).exists():
        return [1.0], 3600.0
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return [float(x) for x in raw[period]], float(raw.get("bin_minutes", 15)) * 60


class Router:
    """Camino más corto por tiempo libre entre nodos, devuelto como lista de edge_id."""

    def __init__(self, net: Network) -> None:
        self.g = nx.DiGraph()
        for e in net.edges.values():
            # si hay arcos paralelos u→v, se queda el más rápido
            if not self.g.has_edge(e.u, e.v) or self.g[e.u][e.v]["w"] > e.free_time_s:
                self.g.add_edge(e.u, e.v, w=e.free_time_s, id=e.id)
        self._cache: dict[tuple[str, str], list[str] | None] = {}

    def route(self, origin: str, dest: str) -> list[str] | None:
        key = (origin, dest)
        if key not in self._cache:
            try:
                nodes = nx.shortest_path(self.g, origin, dest, weight="w")
                self._cache[key] = [self.g[a][b]["id"] for a, b in zip(nodes, nodes[1:])] or None
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                self._cache[key] = None
        return self._cache[key]


def schedule_background(sim: Simulation, net: Network, od: list[ODPair], horizon_s: float,
                        demand_mult: float = 1.0, profile: list[float] | None = None,
                        bin_s: float = 900.0, t0: float = 0.0, router: Router | None = None) -> dict:
    """Agenda los viajes de fondo en `sim` entre t0 y t0 + horizon_s. Devuelve un resumen."""
    router = router or Router(net)
    profile = profile or [1.0]
    n_sched, unroutable = 0, 0
    for pair in od:
        route = router.route(pair.origin, pair.dest)
        if route is None:
            unroutable += 1
            continue
        t = t0
        while True:
            mult = profile[min(int((t - t0) // bin_s), len(profile) - 1)] * demand_mult
            rate = pair.veh_per_h * mult / 3600.0
            if rate <= 0:
                t += bin_s
                if t >= t0 + horizon_s:
                    break
                continue
            t += sim.rng.expovariate(rate)
            if t >= t0 + horizon_s:
                break
            sim.add_vehicle(route, t=t)
            n_sched += 1
    return {"scheduled": n_sched, "od_pairs": len(od), "unroutable_pairs": unroutable}
