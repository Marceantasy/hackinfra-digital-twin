# ClearCancha · HackInfra Track 02: Digital Twins para la movilidad urbana

**ClearCancha**: un agente que gestiona los semáforos para despejarle el camino a las ambulancias, probado en un gemelo digital de Ñuñoa.

> ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.

Proyecto de Marcelo, Conso y Mario para [Hack Infra Futuro 2026](https://hackinfrafuturo.cl).

- 🗺️ Plan: [ROADMAP.md](ROADMAP.md)
- 🤝 Cómo trabajamos (humanos y agentes): [AGENTS.md](AGENTS.md), con un worktree por tarea
- 🧭 Decisiones: [decisions/](decisions/)

## Setup
```bash
git clone https://github.com/Marceantasy/hackinfra-digital-twin.git
cd hackinfra-digital-twin
cp .env.example .env            # completa las keys (pídelas al equipo)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Demo en un comando
```bash
make demo          # crea .venv, instala dependencias, levanta la API (red real) y el frontend
make demo-recorte  # lo mismo, con el recorte de Irarrázaval (data/demo, un semáforo por cruce; mapa más chico)
make demo-mock     # lo mismo, pero con la red mock
make api           # solo la API
make help          # todos los atajos (test, sweep, mocks, clean)
```
En **Windows** (sin `make`): `powershell -ExecutionPolicy Bypass -File scripts\demo.ps1` (opciones `-Mock`, `-NoApp`).

- La API queda en http://localhost:8000 (`/docs` tiene la documentación interactiva) y el frontend en http://localhost:5173.
- El frontend se lanza con `npm run dev` dentro de `app/` y recibe `VITE_API_URL` y `VITE_WS_URL`. Si `app/package.json` todavía no existe, solo se levanta la API.
- Ctrl+C cierra todo. Requisitos: Python 3.11+ y, para el frontend, Node 20+.
- **Agente (Velum Labs):** la caché de sus decisiones (`outputs/agent_cache/`, no se sube a git) se llena sola, pero el primer
  viaje de cada situación tarda 10–20 s. Para dejarla lista antes de la demo, con la API arriba **y la misma red que usarás**
  (`make api` o `DATA_DIR=data/demo`) y `VELUM_API_KEY` en `.env`: `python scripts/precalentar_agente.py --repetir 2`. Reinicia y pausa
  la simulación y mide los viajes de los escenarios de un clic; la 2.ª corrida sale de la caché (0,3 s). Solo vale si el estado de
  tráfico al despachar es el mismo (tras reiniciar y pausar); si no, el agente en vivo sigue la regla.

## Correr
```bash
uvicorn api.main:app --reload --port 8000   # API + simulación en vivo
DATA_DIR=data/demo uvicorn api.main:app --port 8000   # la demo: recorte de Irarrázaval con un semáforo por cruce (decisión 0016)
python data/build_demo.py                   # regenera data/demo/ (red recortada, semáforos, demanda y frames de respaldo)
# usa data/ si existe data/network.geojson; si no, data/mock/ (o fija DATA_DIR=...)
python -m sim.scenario --data data/mock --minutes 30 --out outputs/frames.jsonl   # simulación por CLI
python data/mock/make_mocks.py              # regenera los mocks del contrato (decisión 0006)
pytest -q                                   # tests
cd app && npm install && npm run dev        # frontend en http://localhost:5173 (usa la API si está arriba; si no, los mocks)
```

### API (decisión 0006)
| Endpoint | Qué hace |
|---|---|
| `GET /network` | Red (GeoJSON) |
| `GET /signals` | Programación efectiva de los semáforos |
| `GET /sim/state` | Parámetros, estado y resumen (viajes completados y pendientes, ocupación máxima) |
| `POST /sim/start` | `{demand_mult: 0–3, period: "punta"\|"valle", seed}`: reinicia la simulación |
| `POST /sim/control` | `{action: "play"\|"pause", speed: 1–100}` |
| `WS /sim/stream` | Un frame cada 0,25 s de reloj (`t`, `edges[occupancy, queue]`, `vehicles`, `signals`) |
| `POST /trip` | `{vehicle_type: "ambulancia"\|"bomberos", origin: [lat, lon], dest: [lat, lon], strategy: "base"\|"prioridad"\|"ruteo"\|"ruteo_prioridad"\|"prioridad_vaciado"\|"vaciado_adaptativo", inject}`: mide el viaje sobre una copia del estado y lo inyecta en vivo (`ola_verde` → 501, pendiente) |

## Estructura
| Carpeta | Contenido |
|---|---|
| `sim/` | Motor del simulador (eventos discretos) |
| `api/` | API FastAPI + WebSocket |
| `data/` | Red, semáforos y demanda; `data/mock/` con datos falsos del contrato |
| `app/` | Frontend Vite + React + deck.gl |
| `research/` | Investigación (Fase 1) |
| `docs/` | Ficha y pitch |
| `outputs/` | Resultados de simulación (solo `outputs/precalc/` se versiona) |
