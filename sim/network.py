"""Construye el simulador desde los archivos del contrato (decisión 0006).

- `load_network(path)`: lee network.geojson y devuelve `Network`, con los arcos, la geometría
  de cada arco, los controles por nodo y los accesos secundarios (donde aplican pare y ceda el paso).
- `load_signals(path, net)`: lee signals.json. A los nodos con `control="signal"` que no
  aparecen en el archivo les genera un semáforo por defecto de 2 fases agrupando los accesos por eje
  (N-S / O-P), para que el motor funcione con la red real antes de tener los tiempos de Webster.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from sim.engine import Edge, Signal

DEFAULT_CYCLE_S = 90.0
DEFAULT_LOST_S = 5.0  # todo rojo / despeje por fase


@dataclass
class Network:
    edges: dict[str, Edge]
    geometry: dict[str, list[tuple[float, float]]]  # edge_id -> [(lon, lat), ...]
    cumlen: dict[str, list[float]]  # edge_id -> distancia acumulada (m) por vértice
    node_xy: dict[str, tuple[float, float]]  # node_id -> (lon, lat)
    control: dict[str, str]  # node_id -> signal | stop | give_way | none
    names: dict[str, str] = field(default_factory=dict)
    minor_edges: set[str] = field(default_factory=set)
    out_edges: dict[str, list[str]] = field(default_factory=dict)
    in_edges: dict[str, list[str]] = field(default_factory=dict)

    @property
    def stops(self) -> set[str]:
        return {n for n, c in self.control.items() if c == "stop"}

    @property
    def give_ways(self) -> set[str]:
        return {n for n, c in self.control.items() if c == "give_way"}

    @property
    def signal_nodes(self) -> set[str]:
        return {n for n, c in self.control.items() if c == "signal"}

    def nearest_node(self, lat: float, lon: float) -> str:
        k = math.cos(math.radians(lat))
        return min(self.node_xy, key=lambda n: ((self.node_xy[n][0] - lon) * k) ** 2 + (self.node_xy[n][1] - lat) ** 2)


def _dist_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((b[0] - a[0]) * k, b[1] - a[1]) * 111_320


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Rumbo de a→b en grados desde el norte (0–360)."""
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.degrees(math.atan2((b[0] - a[0]) * k, b[1] - a[1])) % 360


def _rank(e: Edge) -> tuple[int, float]:
    return (e.lanes, e.maxspeed_kmh)


def load_network(path: str | Path) -> Network:
    gj = json.loads(Path(path).read_text(encoding="utf-8"))
    edges: dict[str, Edge] = {}
    geometry, cumlen, names = {}, {}, {}
    node_xy: dict[str, tuple[float, float]] = {}
    control: dict[str, str] = {}
    for f in gj["features"]:
        p, g = f["properties"], f["geometry"]
        if g["type"] == "Point":
            nid = str(p["node_id"])
            node_xy[nid] = (g["coordinates"][0], g["coordinates"][1])
            control[nid] = p.get("control") or "none"
        elif g["type"] == "LineString":
            eid = str(p["edge_id"])
            e = Edge(eid, str(p["u"]), str(p["v"]), float(p["length_m"]), int(p.get("lanes") or 1),
                     float(p.get("maxspeed_kmh") or 50), int(p.get("storage_veh") or 0))
            edges[eid] = e
            coords = [tuple(c[:2]) for c in g["coordinates"]]
            geometry[eid] = coords
            acc = [0.0]
            for a, b in zip(coords, coords[1:]):
                acc.append(acc[-1] + _dist_m(a, b))
            # escala la geometría al largo oficial del arco (length_m manda)
            scale = e.length_m / acc[-1] if acc[-1] > 0 else 1.0
            cumlen[eid] = [x * scale for x in acc]
            names[eid] = p.get("name") or ""
    for e in edges.values():  # nodos sin Point explícito
        for nid, xy in ((e.u, geometry[e.id][0]), (e.v, geometry[e.id][-1])):
            node_xy.setdefault(nid, xy)
            control.setdefault(nid, "none")

    out_edges: dict[str, list[str]] = {}
    in_edges: dict[str, list[str]] = {}
    for e in edges.values():
        out_edges.setdefault(e.u, []).append(e.id)
        in_edges.setdefault(e.v, []).append(e.id)

    # accesos secundarios en pares/ceda el paso: los de menor jerarquía (pistas, velocidad).
    # Si todos los accesos son iguales (pare en todos los sentidos), todos son secundarios.
    minor: set[str] = set()
    for nid, c in control.items():
        if c not in ("stop", "give_way"):
            continue
        inc = [edges[i] for i in in_edges.get(nid, [])]
        if not inc:
            continue
        top = max(_rank(e) for e in inc)
        lows = [e.id for e in inc if _rank(e) < top]
        minor.update(lows or [e.id for e in inc])

    return Network(edges, geometry, cumlen, node_xy, control, names, minor, out_edges, in_edges)


def _movements(net: Network, in_ids: list[str], node: str) -> set[tuple[str, str]]:
    movs = set()
    outs = net.out_edges.get(node, [])
    for a in in_ids:
        targets = [b for b in outs if net.edges[b].v != net.edges[a].u] or outs  # sin U-turn salvo calle ciega
        movs.update((a, b) for b in targets)
    return movs


def default_signal(net: Network, node: str) -> Signal:
    """Semáforo de 2 fases agrupando los accesos por eje (N-S vs O-P)."""
    ns, ew = [], []
    for a in net.in_edges.get(node, []):
        coords = net.geometry[a]
        b = bearing_deg(coords[-2], coords[-1]) % 180
        (ew if 45 <= b < 135 else ns).append(a)
    groups = [g for g in (ew, ns) if g]
    usable = DEFAULT_CYCLE_S - DEFAULT_LOST_S * 2
    if len(groups) == 1:  # p. ej. semáforo peatonal a mitad de cuadra: verde vehicular + fase peatonal
        phases = [(usable * 0.7, _movements(net, groups[0], node)), (usable * 0.3, set())]
    else:
        phases = [(usable / 2, _movements(net, g, node)) for g in groups]
    # tiempo perdido como todo rojo al final de cada fase
    expanded = []
    for g, m in phases:
        expanded += [(g, m), (DEFAULT_LOST_S, set())]
    return Signal(node, DEFAULT_CYCLE_S, expanded)


def load_signals(path: str | Path | None, net: Network) -> dict[str, Signal]:
    signals: dict[str, Signal] = {}
    if path and Path(path).exists():
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        for nid, s in raw.items():
            phases = [(float(ph["green_s"]), {(str(a), str(b)) for a, b in ph["movements"]}) for ph in s["phases"]]
            used = sum(g for g, _ in phases)
            if used < s["cycle_s"]:  # el resto del ciclo es todo rojo
                phases.append((float(s["cycle_s"]) - used, set()))
            signals[str(nid)] = Signal(str(nid), float(s["cycle_s"]), phases, float(s.get("offset_s", 0)))
    for nid in net.signal_nodes:
        if nid not in signals and net.in_edges.get(nid):
            signals[nid] = default_signal(net, nid)
    return signals
