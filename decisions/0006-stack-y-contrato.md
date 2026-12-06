# 0006: Stack de la demo y contrato de datos

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** Marcelo, Conso, Mario

## Stack
- **Simulador:** Python 3.11, `osmnx`, `networkx`, `heapq` (en `sim/`).
- **Campos extra de `POST /trip`** (agregados en la Fase 3; los anteriores no cambian): `vehicle_id` (para destacarlo en el stream; el frame lo trae con `special` = tipo), `route_coords` ([[lon, lat], …] para dibujar la ruta), `t_start`, `origin_node`, `dest_node` e `injected`. El body acepta `inject: bool` (default `true`). Errores: `422` si no hay ruta o el origen es igual al destino; `501` para `ola_verde` mientras no esté implementada. Con `prioridad`, la respuesta trae además `preempted_signals` ([{node_id, t_start, t_end}]) y los frames traen `signals[].preempt: bool` para pintar los cruces con prioridad activa. El efecto en el tráfico de fondo (`background`) se mide en una ventana fija de 900 s desde `t_start`, igual para todas las estrategias.

**API:** FastAPI + WebSocket (en `api/`).
- **Frontend:** Vite + React + deck.gl (`PathLayer` para las calles coloreadas, `HeatmapLayer`, `ScatterplotLayer`) + MapLibre (en `app/`).

## Modo de la demo
- **En vivo:** el backend simula y emite frames por WebSocket; el usuario elige el tipo de emergencia, el origen, el destino y la demanda.
- **`GET /coverage?lat=&lon=&vehicle_type=&thresholds=`** (F1, Fase 4c): isócronas desde el cruce más cercano. Responde `{origin_node, t, thresholds_s, edges: [{edge_id, t_base_s, t_prio_s}], summary: {base, prioridad}}`, con `summary.<k>.pct_len_<min>min` = % del largo total de la red alcanzable dentro del umbral. `t_*_s` es el tiempo hasta el final del arco; los inalcanzables no aparecen. `thresholds` (opcional, segundos separados por coma, hasta 4, 30–1800) por defecto `120,180,240` (el handoff proponía `240,480`, pero el área mide ~1,6 km y a 8 min ya se cubre el 100 %). Costo base = `dynamic_cost`; costo con prioridad = `free_time + 0,5 × fila × headway` (`SUPUESTO`, `sim/coverage.py`). Errores: `422` por umbrales inválidos.
- **Respaldo precalculado:** algunos escenarios clave (por ejemplo, ambulancia y bomberos × demanda 100/150 % × las 4 estrategias) se guardan como secuencias de frames + `trip_result` en `outputs/precalc/`. El frontend tiene un modo que los reproduce sin backend en vivo.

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
  "vehicles": [ { "id": "v9", "lon": -70.61, "lat": -33.43, "speed": 3.2, "special": null } ],
  "signals": [ { "node_id": "n4", "phase": 1 } ] }
```

`special` es `null` en los autos de fondo, y `"ambulancia"` o `"bomberos"` en el vehículo de emergencia.

**Resultado de viaje** (`POST /trip`)
```json
{ "strategy": "base", "vehicle_type": "ambulancia", "t_free_s": 210, "t_real_s": 395, "delay_s": 185, "stops": 4,
  "waits": [ { "node_id": "n4", "wait_s": 38 } ],
  "slowest_edge": "e17", "route": ["e1", "e5", "e17"],
  "background": { "trips_completed": 812, "trips_pending": 64, "total_delay_s": 50231 } }
```

**API:** `GET /network`, `POST /sim/start {demand_mult, period: "punta"|"valle", seed}`, `POST /sim/control {action: "play"|"pause", speed}`, `POST /trip {vehicle_type: "ambulancia"|"bomberos", origin: [lat, lon], dest: [lat, lon], strategy: "base"|"anticipada_ruteo"|"agente_ruteo"} (decisión 0023: las demás salieron de la API)`, `WS /sim/stream`.

## Consecuencias
Desde H1 hay mocks de estos archivos en `data/mock/`, para que el motor, los datos y el frontend avancen en paralelo.

**Campos extra de `signals[]` en los frames** (6 dic; solo se agregan): `preempt_edge` (acceso con verde forzado por la prioridad, o `null`) y `preempt_green` (si ese verde ya empezó o todavía corre el despeje de 4 s). En la API en vivo (`SmoothFrames`), la prioridad se sigue informando hasta que la emergencia *dibujada* pasa el cruce, aunque el motor ya la haya liberado. Así el mapa nunca la muestra pasando en rojo.

**Turno de llamadas SAMU (F2, 6 dic; endpoints nuevos):**
- `POST /calls/start {rate_per_h (0–30], strategy, mix: {ambulancia, bomberos}, seed}` → estadísticas del turno.
- `POST /calls/stop` → estadísticas, ya detenido y limpio.
- `GET /calls/stats` → `{running, shift_id, strategy, rate_per_h, threshold_s, n_called, n_measured, n_arrived, failed, chosen: {pct_under, mean_delay_s, p90_travel_s}, base: {...}, recent: [{vehicle_id, vehicle_type, origin, dest_node, t_call, travel_s, delay_s, base_travel_s, base_delay_s, arrived}]}`.
- `POST /sim/start` (el slider) detiene y limpia el turno; el reinicio automático del ciclo no lo hace. Umbral: decisión 0025.

**Turno SAMU con ida y vuelta (6 dic, ~08:00; cambia `GET /calls/stats`, su único consumidor es el panel del frontend):**
- **Agrega:** `on_scene_s`, `hospital: {label, pos: [lat, lon]}`; en `chosen` y `base`, `mean_total_s` (llamada → hospital).
- **`recent[]` pasa a ser una fila por llamada:** `{n, vehicle_id, phase: ida|en_lugar|vuelta|en_hospital|interrumpida|sin_ruta, t_call, dest: [lat, lon], dest_node, ida_s, base_ida_s, vuelta_s, base_vuelta_s, total_s, base_total_s, delay_s, base_delay_s, arrived}`. `arrived` significa que ya llegó de vuelta al hospital, y `delay_s` suma los dos tramos.
- `mix` de `POST /calls/start` es obsoleto (solo ambulancias). Ver la enmienda de la 0025.

