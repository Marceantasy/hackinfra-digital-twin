# HackInfra · Track 02: Digital Twins para la movilidad urbana

> ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.

Proyecto de Marcelo, Consu y Mario para [Hack Infra Futuro 2026](https://hackinfrafuturo.cl).

- 🗺️ Plan: [ROADMAP.md](ROADMAP.md)
- 🤝 Cómo trabajamos (humanos y agentes): [AGENTS.md](AGENTS.md)
- 🧭 Decisiones: [decisions/](decisions/)

## Setup
```bash
git clone https://github.com/Marceantasy/hackinfra-digital-twin.git
cd hackinfra-digital-twin
cp .env.example .env            # completa las keys (pídelas al equipo)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Correr (modo mock, por ahora)
```bash
python data/mock/make_mocks.py          # regenera los mocks del contrato (decisión 0006)
uvicorn api.main:app --reload --port 8000
# GET http://localhost:8000/network  ·  WS ws://localhost:8000/sim/stream
pytest -q                               # tests
```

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
