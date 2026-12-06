"""Isócronas de cobertura: tiempo de llegada desde un nodo a cada arco, sin y con prioridad semafórica.

Dos costos por arco, sobre el mismo estado de tráfico:
- base: `dynamic_cost` (tiempo libre + fila × headway + espera media en rojo), el mismo del ruteo A*.
- prioridad: `free_time + PRIO_QUEUE_FRAC × fila × headway`, sin espera en rojo.
  SUPUESTO: la prioridad vacía la fila de adelante y en promedio la emergencia queda a mitad de la fila.
"""
from __future__ import annotations

import heapq

from sim.emergency import dynamic_cost
from sim.engine import Simulation

PRIO_QUEUE_FRAC = 0.5  # SUPUESTO (ver arriba)
THRESHOLDS_S = (120.0, 180.0, 240.0)  # 2, 3 y 4 min: el área mide ~1,6 km y a 8 min ya cubre el 100 %


def edge_costs(sim: Simulation) -> tuple[dict[str, float], dict[str, float]]:
    """(costo base, costo con prioridad) por arco. Debe llamarse con el candado de la simulación tomado."""
    base, prio = {}, {}
    for eid, e in sim.edges.items():
        base[eid] = dynamic_cost(sim, eid)
        prio[eid] = e.free_time_s + PRIO_QUEUE_FRAC * len(e.queue) * e.headway_s
    return base, prio


def dijkstra_nodes(edges: list[tuple[str, str, str]], cost: dict[str, float], origin: str) -> dict[str, float]:
    """Tiempo mínimo desde `origin` a cada nodo. `edges` = [(eid, u, v)]."""
    out: dict[str, list[tuple[str, float]]] = {}
    for eid, u, v in edges:
        out.setdefault(u, []).append((v, cost[eid]))
    dist = {origin: 0.0}
    heap = [(0.0, origin)]
    while heap:
        d, n = heapq.heappop(heap)
        if d > dist.get(n, float("inf")):
            continue
        for v, w in out.get(n, ()):
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return dist


def compute_coverage(edges: list[tuple[str, str, str, float]], base: dict[str, float], prio: dict[str, float],
                     origin: str, thresholds_s=THRESHOLDS_S) -> dict:
    """`edges` = [(eid, u, v, length_m)]. Devuelve `edges` y `summary` del contrato de GET /coverage."""
    topo = [(eid, u, v) for eid, u, v, _ in edges]
    db, dp = dijkstra_nodes(topo, base, origin), dijkstra_nodes(topo, prio, origin)
    total = sum(L for *_, L in edges) or 1.0
    out, within = [], {"base": [0.0] * len(thresholds_s), "prioridad": [0.0] * len(thresholds_s)}
    for eid, u, v, L in edges:
        if u not in db:  # inalcanzable
            continue
        tb, tp = db[u] + base[eid], dp[u] + prio[eid]
        tp = min(tp, tb)  # la prioridad nunca empeora (el costo ya es ≤; protege del redondeo)
        out.append({"edge_id": eid, "t_base_s": round(tb, 1), "t_prio_s": round(tp, 1)})
        for i, th in enumerate(thresholds_s):
            within["base"][i] += L * (tb <= th)
            within["prioridad"][i] += L * (tp <= th)
    summary = {k: {f"pct_len_{th / 60:g}min": round(100 * v[i] / total, 1) for i, th in enumerate(thresholds_s)}
               for k, v in within.items()}
    return {"thresholds_s": list(thresholds_s), "edges": out, "summary": summary}
