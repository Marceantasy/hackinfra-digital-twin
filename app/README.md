# app/: frontend (Vite + React + deck.gl + MapLibre)

Pendiente: tarea "Esqueleto del frontend" del ROADMAP. Mientras tanto se puede consumir la API mock (`uvicorn api.main:app --port 8000`):
- `GET /network`, `GET /signals`, `POST /trip`, `POST /sim/start`, `POST /sim/control`
- `WS ws://localhost:8000/sim/stream` → frames JSON (decisión 0006)
