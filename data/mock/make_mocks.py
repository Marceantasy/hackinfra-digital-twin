"""Genera los archivos mock del contrato (decisión 0006) en data/mock/.

Red de juguete: grilla 3x3 de cruces (~150 m entre cruces) cerca de Providencia,
calles doble sentido, semáforo en el cruce central, pares y ceda el paso en algunos.
Los datos son FALSOS: solo sirven para que frontend, API y motor avancen en paralelo.

Uso:  python data/mock/make_mocks.py
"""
from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path

OUT = Path(__file__).parent
LAT0, LON0 = -33.4300, -70.6200  # esquina SO de la grilla (aprox. Providencia)
DLAT, DLON = 0.00135, 0.0016  # ~150 m
N = 3
VEH_LEN_M = 7.0

random.seed(42)


def node_id(i: int, j: int) -> str:
    return f"n{i}{j}"


def node_coord(i: int, j: int) -> tuple[float, float]:
    return (LON0 + j * DLON, LAT0 + i * DLAT)  # (lon, lat)


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


CONTROL = {"n11": "signal", "n01": "stop", "n21": "stop", "n10": "give_way", "n12": "give_way"}
STREET_NAMES_H = ["Calle Sur (mock)", "Av. Central (mock)", "Calle Norte (mock)"]
STREET_NAMES_V = ["Calle Oeste (mock)", "Av. Media (mock)", "Calle Este (mock)"]


def build_network() -> dict:
    features = []
    for i in range(N):
        for j in range(N):
            lon, lat = node_coord(i, j)
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {"node_id": node_id(i, j), "control": CONTROL.get(node_id(i, j), "none")},
            })
    edges = []
    for i in range(N):
        for j in range(N):
            for di, dj in ((0, 1), (1, 0)):
                ni, nj = i + di, j + dj
                if ni >= N or nj >= N:
                    continue
                name = STREET_NAMES_H[i] if di == 0 else STREET_NAMES_V[j]
                is_av = "Av." in name
                for u, v in ((node_id(i, j), node_id(ni, nj)), (node_id(ni, nj), node_id(i, j))):
                    edges.append((u, v, name, 2 if is_av else 1, 50 if is_av else 40))
    coords = {node_id(i, j): node_coord(i, j) for i in range(N) for j in range(N)}
    for k, (u, v, name, lanes, vmax) in enumerate(edges):
        length = haversine_m(coords[u], coords[v])
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [list(coords[u]), list(coords[v])]},
            "properties": {
                "edge_id": f"e{k}", "u": u, "v": v, "name": name,
                "length_m": round(length, 1), "lanes": lanes, "maxspeed_kmh": vmax,
                "storage_veh": int(length * lanes // VEH_LEN_M),
            },
        })
    return {"type": "FeatureCollection", "features": features}


def edges_of(net: dict) -> list[dict]:
    return [f for f in net["features"] if f["geometry"]["type"] == "LineString"]


def build_signals(net: dict) -> dict:
    inc = [e["properties"] for e in edges_of(net) if e["properties"]["v"] == "n11"]
    out = [e["properties"] for e in edges_of(net) if e["properties"]["u"] == "n11"]

    def movements(axis_nodes: set[str]) -> list[list[str]]:
        return [[a["edge_id"], b["edge_id"]] for a in inc if a["u"] in axis_nodes for b in out if b["v"] != a["u"]]

    return {"n11": {"cycle_s": 90, "offset_s": 0, "phases": [
        {"green_s": 45, "movements": movements({"n10", "n12"})},  # eje oriente-poniente (avenida)
        {"green_s": 35, "movements": movements({"n01", "n21"})},  # eje norte-sur
    ]}}


def build_demand() -> list[tuple[str, str, int]]:
    border = [node_id(i, j) for i in range(N) for j in range(N) if node_id(i, j) != "n11"]
    rows = []
    for o in border:
        for d in border:
            if o != d:
                rows.append((o, d, random.choice([20, 40, 60, 80])))
    return rows


def build_frames(net: dict, n_frames: int = 60, dt: float = 5.0) -> list[dict]:
    edges = edges_of(net)
    frames = []
    vehicles = [{"id": f"v{k}", "edge": random.choice(edges), "pos": random.random()} for k in range(40)]
    amb = {"id": "amb1", "path": [e for e in edges if e["properties"]["name"] == "Av. Central (mock)"
                                  and e["properties"]["u"] < e["properties"]["v"]], "pos": 0.0}
    for f in range(n_frames):
        t = f * dt
        frame_edges = []
        for e in edges:
            p = e["properties"]
            base = 0.5 + 0.45 * math.sin(t / 40 + int(p["edge_id"][1:]))
            occ = max(0.0, min(1.0, base + (0.25 if "Av." in p["name"] else 0)))
            frame_edges.append({"edge_id": p["edge_id"], "occupancy": round(occ, 2),
                                "queue": int(occ * p["storage_veh"])})
        frame_veh = []
        for v in vehicles:
            v["pos"] += 0.08
            if v["pos"] >= 1:
                v["edge"], v["pos"] = random.choice(edges), 0.0
            (x1, y1), (x2, y2) = v["edge"]["geometry"]["coordinates"]
            frame_veh.append({"id": v["id"], "lon": round(x1 + (x2 - x1) * v["pos"], 6),
                              "lat": round(y1 + (y2 - y1) * v["pos"], 6),
                              "speed": round(random.uniform(0, 12), 1), "special": None})
        amb["pos"] = min(len(amb["path"]) - 1e-6, amb["pos"] + 0.05)
        seg = amb["path"][int(amb["pos"])]
        (x1, y1), (x2, y2) = seg["geometry"]["coordinates"]
        r = amb["pos"] - int(amb["pos"])
        frame_veh.append({"id": "amb1", "lon": round(x1 + (x2 - x1) * r, 6), "lat": round(y1 + (y2 - y1) * r, 6),
                          "speed": 10.0, "special": "ambulancia"})
        frames.append({"t": t, "edges": frame_edges, "vehicles": frame_veh,
                       "signals": [{"node_id": "n11", "phase": 0 if (t % 90) < 45 else 1}]})
    return frames


def build_trip_results(net: dict) -> list[dict]:
    route = [e["properties"]["edge_id"] for e in edges_of(net)
             if e["properties"]["name"] == "Av. Central (mock)" and e["properties"]["u"] < e["properties"]["v"]]
    t_free = 22
    out = []
    for strategy, t_real, stops, total_delay in (("base", 95, 3, 50231), ("prioridad", 41, 1, 51870),
                                                 ("ruteo", 63, 2, 50410), ("ola_verde", 48, 1, 50950)):
        for vtype, extra in (("ambulancia", 0), ("bomberos", 9)):
            out.append({
                "strategy": strategy, "vehicle_type": vtype, "t_free_s": t_free, "t_real_s": t_real + extra,
                "delay_s": t_real + extra - t_free, "stops": stops,
                "waits": [{"node_id": "n11", "wait_s": max(0, t_real + extra - t_free - 10)}],
                "slowest_edge": route[0], "route": route,
                "background": {"trips_completed": 812, "trips_pending": 64, "total_delay_s": total_delay},
            })
    return out


def main() -> None:
    net = build_network()
    (OUT / "network.geojson").write_text(json.dumps(net, indent=1), encoding="utf-8")
    (OUT / "signals.json").write_text(json.dumps(build_signals(net), indent=1), encoding="utf-8")
    with open(OUT / "demand.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["origin_node", "dest_node", "veh_per_h"])
        w.writerows(build_demand())
    profile = {"punta": [0.6, 0.8, 1.0, 1.0, 0.9, 0.7], "valle": [0.4, 0.4, 0.5, 0.5, 0.4, 0.4],
               "bin_minutes": 15, "nota": "multiplicador de demand.csv por bloque de 15 min (MOCK)"}
    (OUT / "demand_profile.json").write_text(json.dumps(profile, indent=1), encoding="utf-8")
    with open(OUT / "frames.jsonl", "w", encoding="utf-8") as fh:
        for fr in build_frames(net):
            fh.write(json.dumps(fr) + "\n")
    (OUT / "trip_results.json").write_text(json.dumps(build_trip_results(net), indent=1), encoding="utf-8")
    print("mocks generados en", OUT)


if __name__ == "__main__":
    main()
