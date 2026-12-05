# app/: frontend (Vite + React + deck.gl + MapLibre)

Pendiente: tarea "Esqueleto del frontend" del ROADMAP.

La API ya corre con el **motor real** (`uvicorn api.main:app --port 8000`). Los endpoints están en el README principal. Para el mapa:
- `GET /network` → `PathLayer` con las calles (unir por `edge_id`) + íconos para los nodos con `control`.
- `WS ws://localhost:8000/sim/stream` → cada frame trae `edges[].occupancy` (0–1; color blanco → rojo) y `vehicles[]` (`lon`, `lat`, `speed`, `special`).
- Slider de demanda → `POST /sim/start {demand_mult}`; play/pausa/velocidad → `POST /sim/control`.
