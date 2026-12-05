# 0006: Stack de la demo y contrato de datos

- **Fecha:** 2026-12-05
- **Estado:** Propuesta (aceptar en la Fase 0)
- **Quién decide:** Marcelo + Mario

## Stack
- **Simulador:** Python 3.11, `osmnx`, `networkx`, `heapq` (en `sim/`).
- **API:** FastAPI + WebSocket (en `api/`).
- **Frontend:** Vite + React + deck.gl (`PathLayer` para las calles coloreadas, `HeatmapLayer`, `ScatterplotLayer`) + MapLibre (en `app/`).

## Contrato (no se cambia sin avisar a los tres)

**`data/network.geojson`** (FeatureCollection)
- `LineString`: `{edge_id, u, v, name, length_m, lanes, maxspeed_kmh, storage_veh}`
- `Point`: `{node_id, control: "signal" | "stop" | "give_way" | "none"}`

**`data/signals.json`**
```json
{ "<node_id>": { "cycle_s": 90, "offset_s": 0,
  "phases": [ { "green_s": 40, "movements": [["<in_edge>", "<out_edge>"]] } ] } }
```

**`data/demand.csv`**: `origin_node,dest_node,veh_per_h`. La curva punta/valle va en `data/demand_profile.json`.

**Frame de simulación** (WS `/sim/stream`, cada N s simulados)
```json
{ "t": 120.0,
  "edges": [ { "edge_id": "e1", "occupancy": 0.73, "queue": 11 } ],
  "vehicles": [ { "id": "v9", "lon": -70.61, "lat": -33.43, "speed": 3.2, "special": false } ],
  "signals": [ { "node_id": "n4", "phase": 1 } ] }
```

**Resultado de viaje** (`POST /trip`)
```json
{ "strategy": "base", "t_free_s": 210, "t_real_s": 395, "delay_s": 185, "stops": 4,
  "waits": [ { "node_id": "n4", "wait_s": 38 } ],
  "slowest_edge": "e17", "route": ["e1", "e5", "e17"],
  "background": { "trips_completed": 812, "trips_pending": 64, "total_delay_s": 50231 } }
```

**API:** `GET /network`, `POST /sim/start {demand_mult, period: "punta"|"valle", seed}`, `POST /sim/control {action: "play"|"pause", speed}`, `POST /trip {origin: [lat, lon], dest: [lat, lon], strategy}`, `WS /sim/stream`.

## Consecuencias
Desde H1 hay mocks de estos archivos en `data/mock/`, para que el motor, los datos y el frontend avancen en paralelo.
