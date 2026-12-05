"""Extrae la red vial real desde OpenStreetMap según el contrato de la decisión 0006.

Uso:
    python data/extract_network.py --center -33.4548 -70.6050 --radius 800   # data/network.geojson
    python data/extract_network.py --area irarrazaval                        # área predefinida
    python data/extract_network.py --compare            # tabla en research/comparacion-areas.md

Las descargas se cachean en data/raw/osm_cache (no se versiona).
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VEH_LEN_M = 7.0
SNAP_MAX_M = 50.0  # SUPUESTO: un semáforo/pare a <= 50 m de un cruce pertenece a ese cruce

# SUPUESTO: centros aproximados de las tres áreas candidatas (decisión 0007)
AREAS = {
    "providencia": ("Providencia–Alameda", -33.4372, -70.6345),
    "irarrazaval": ("Irarrázaval", -33.4545, -70.6045),
    "vicuna": ("Vicuña Mackenna", -33.4560, -70.6300),
}

# SUPUESTO: valores usados solo cuando OSM no trae el dato.
# (pistas por sentido, velocidad máxima km/h). El límite urbano legal en Chile es 50 km/h.
DEFAULTS = {
    "motorway": (3, 80), "trunk": (3, 60), "primary": (3, 50), "secondary": (2, 50),
    "tertiary": (2, 50), "unclassified": (1, 40), "residential": (1, 40), "living_street": (1, 20),
}
FALLBACK = (1, 40)

# Servidores públicos de Overpass: si uno está saturado se prueba el siguiente.
OVERPASS = ("https://overpass-api.de/api", "https://overpass.private.coffee/api",
            "https://maps.mail.ru/osm/tools/overpass/api")

# Si un nodo tiene más de un tipo de control, gana el primero.
CONTROLS = (("traffic_signals", "signal"), ("stop", "stop"), ("give_way", "give_way"))


def values(raw) -> list[str]:
    """Normaliza un tag de OSM (None, texto, lista de tramos fusionados o 'a;b')."""
    if raw is None:
        return []
    items = raw if isinstance(raw, list) else [raw]
    return [part.strip() for item in items for part in str(item).split(";") if part.strip()]


def number(raw) -> float | None:
    """Menor número presente en el tag (el tramo más restrictivo)."""
    found = [float(m.group()) for v in values(raw) if (m := re.match(r"\d+(\.\d+)?", v))]
    found = [x for x in found if x > 0]
    return min(found) if found else None


def road_type(data: dict) -> str:
    kinds = values(data.get("highway"))
    return kinds[0].removesuffix("_link") if kinds else ""


def is_oneway(data: dict) -> bool:
    return str(data.get("oneway")) in ("True", "yes", "1", "-1")


def lanes_per_direction(data: dict) -> tuple[int, bool]:
    """(pistas en el sentido del arco, ¿venía en OSM?). `lanes` es el total de la calzada."""
    directed = number(data.get("lanes:backward" if data.get("reversed") is True else "lanes:forward"))
    if directed:
        return max(1, int(directed)), True
    total = number(data.get("lanes"))
    if total:
        return max(1, int(total if is_oneway(data) else total // 2)), True
    return DEFAULTS.get(road_type(data), FALLBACK)[0], False


def maxspeed_kmh(data: dict) -> tuple[float, bool]:
    speed = number(data.get("maxspeed"))
    if speed:
        return speed, True
    return float(DEFAULTS.get(road_type(data), FALLBACK)[1]), False


def snap_controls(G, max_m: float = SNAP_MAX_M) -> tuple[dict, int]:
    """Asigna cada semáforo/pare/ceda al cruce más cercano siguiendo las calles.

    En OSM suelen estar en la línea de detención, no en el nodo del cruce, y la
    simplificación los borraría. Se usa el grafo SIN simplificar. Devuelve
    ({node_id: control}, cantidad de controles sin cruce cercano).
    """
    def neighbors(n):
        return set(G.successors(n)) | set(G.predecessors(n))

    def length(a, b):
        data = G.get_edge_data(a, b) or G.get_edge_data(b, a)
        return min(d.get("length", 0.0) for d in data.values())

    rank = {control: i for i, (_, control) in enumerate(CONTROLS)}
    result: dict = {}
    orphans = 0
    for node, data in G.nodes(data=True):
        control = dict(CONTROLS).get(data.get("highway"))
        if control is None:
            continue
        best = None
        dist = {node: 0.0}
        pending = [node]
        while pending:
            current = min(pending, key=dist.get)
            pending.remove(current)
            if len(neighbors(current)) >= 3:
                best = current
                break
            for nxt in neighbors(current):
                d = dist[current] + length(current, nxt)
                if d <= max_m and d < dist.get(nxt, float("inf")):
                    dist[nxt] = d
                    pending.append(nxt)
        if best is None:
            orphans += 1
        elif best not in result or rank[control] < rank[result[best]]:
            result[best] = control
    return result, orphans


def download(lat: float, lon: float, radius: float):
    import osmnx as ox

    ox.settings.cache_folder = str(ROOT / "data" / "raw" / "osm_cache")
    ox.settings.requests_timeout = 60
    extra = ["lanes:forward", "lanes:backward"]
    ox.settings.useful_tags_way = list(dict.fromkeys([*ox.settings.useful_tags_way, *extra]))
    error = None
    for attempt in range(3):
        for url in OVERPASS:
            ox.settings.overpass_url = url
            ox.settings.overpass_rate_limit = url == OVERPASS[0]  # los otros no publican /status
            try:
                return ox.graph_from_point((lat, lon), dist=radius, network_type="drive", simplify=False)
            except Exception as exc:  # saturación, timeout o corte de red
                error = exc
                print(f"{url} falló ({type(exc).__name__}); probando otro")
        time.sleep(15 * (attempt + 1))
    raise RuntimeError("ningún servidor de Overpass respondió") from error


def build_network(lat: float, lon: float, radius: float) -> tuple[dict, dict]:
    """Devuelve (FeatureCollection del contrato, estadísticas del área)."""
    import osmnx as ox

    raw = download(lat, lon, radius)
    controls, orphans = snap_controls(raw)
    G = ox.simplify_graph(raw)
    G = ox.truncate.largest_component(G, strongly=True)  # todo origen puede llegar a todo destino

    features = []
    for node, data in G.nodes(data=True):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [data["x"], data["y"]]},
            "properties": {"node_id": f"n{node}", "control": controls.get(node, "none")},
        })

    edges = missing_lanes = missing_speed = 0
    total_m = 0.0
    for u, v, data in G.edges(data=True):
        if u == v:
            continue
        lanes, has_lanes = lanes_per_direction(data)
        speed, has_speed = maxspeed_kmh(data)
        missing_lanes += not has_lanes
        missing_speed += not has_speed
        if "geometry" in data:
            coords = [list(c) for c in data["geometry"].coords]
        else:
            coords = [[G.nodes[n]["x"], G.nodes[n]["y"]] for n in (u, v)]
        length = float(data["length"])
        total_m += length
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": coords},
            "properties": {
                "edge_id": f"e{edges}", "u": f"n{u}", "v": f"n{v}",
                "name": " / ".join(dict.fromkeys(values(data.get("name")))) or "(sin nombre)",
                "length_m": round(length, 1), "lanes": lanes, "maxspeed_kmh": round(speed),
                "storage_veh": max(1, int(length * lanes // VEH_LEN_M)),
            },
        })
        edges += 1

    kept = [controls[n] for n in G.nodes if n in controls]
    stats = {
        "nodos": G.number_of_nodes(), "arcos": edges, "km": round(total_m / 1000, 1),
        "semaforos": kept.count("signal"), "pares": kept.count("stop"),
        "ceda": kept.count("give_way"), "sin_cruce": orphans,
        "pct_sin_pistas": round(100 * missing_lanes / max(1, edges)),
        "pct_sin_velocidad": round(100 * missing_speed / max(1, edges)),
    }
    return {"type": "FeatureCollection", "features": features}, stats


def compare(radius: float) -> str:
    rows = []
    for key, (label, lat, lon) in AREAS.items():
        _, s = build_network(lat, lon, radius)
        rows.append(
            f"| {label} | {lat}, {lon} | {s['nodos']} | {s['arcos']} | {s['km']} | {s['semaforos']} "
            f"| {s['pares']} | {s['ceda']} | {s['sin_cruce']} | {s['pct_sin_pistas']} % "
            f"| {s['pct_sin_velocidad']} % |"
        )
        print(key, s)
    return "\n".join([
        "# Comparación de áreas candidatas (insumo de la decisión 0007)",
        "",
        f"Generado con `python data/extract_network.py --compare --radius {radius:g}` desde OpenStreetMap.",
        f"Radio: {radius:g} m (cuadrado de {2 * radius:g} m de lado). Los centros son `SUPUESTO`.",
        "",
        "| Área | Centro | Nodos | Arcos | km | Cruces con semáforo | Pares | Ceda el paso "
        "| Controles sin cruce | Arcos sin pistas | Arcos sin velocidad |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        *rows,
        "",
        "## Cómo se cuenta",
        f"- Cada semáforo, pare o ceda se asigna al cruce más cercano (máx. {SNAP_MAX_M:g} m, `SUPUESTO`).",
        "- Una avenida de doble calzada puede contar como dos cruces.",
        "- \"Controles sin cruce\" son los que quedan a mitad de cuadra (por ejemplo, cruces peatonales).",
        "- Solo se conserva la componente fuertemente conexa de la red para autos.",
        "",
        "## Reglas para atributos faltantes (`SUPUESTO`)",
        "| Tipo de vía | Pistas por sentido | Velocidad máxima (km/h) |",
        "|---|---|---|",
        *[f"| {kind} | {lanes} | {speed} |" for kind, (lanes, speed) in DEFAULTS.items()],
        f"| otro | {FALLBACK[0]} | {FALLBACK[1]} |",
        "",
        "Las vías `*_link` usan la regla de su tipo base. Si `lanes` es el total de una calle de "
        "doble sentido, se divide por 2.",
        "",
    ])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--area", choices=AREAS)
    ap.add_argument("--center", nargs=2, type=float, metavar=("LAT", "LON"))
    ap.add_argument("--radius", type=float, default=800, help="metros (default: 800)")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "network.geojson")
    ap.add_argument("--compare", action="store_true")
    args = ap.parse_args()

    if args.compare:
        out = ROOT / "research" / "comparacion-areas.md"
        out.write_text(compare(args.radius), encoding="utf-8")
        print("tabla en", out)
        return
    if not (args.area or args.center):
        ap.error("indica --area, --center o --compare")
    lat, lon = args.center or AREAS[args.area][1:]
    net, stats = build_network(lat, lon, args.radius)
    args.out.write_text(json.dumps(net, ensure_ascii=False), encoding="utf-8")
    print(stats)
    print("red en", args.out)


if __name__ == "__main__":
    main()
