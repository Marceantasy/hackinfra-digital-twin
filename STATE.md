# STATE: marcelo/make-demo

- **Actualizado:** 22:04 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 5 · `make demo`: levantar la API y el frontend desde cero con un comando
- **Estado:** en curso
- **Objetivo:** `make demo` (Linux/macOS/WSL) y `scripts/demo.ps1` (Windows): venv + deps + API + frontend, con URLs al final

## Hecho
- Claim y worktree

## En curso / sigue
- Makefile (demo, api, app, test, sweep, mocks, clean) + scripts/demo.sh + scripts/demo.ps1
- Healthcheck de la API antes de abrir el frontend; Ctrl+C cierra los dos procesos
- README: sección "Demo en un comando"

## Archivos y carpetas que toco
- Makefile, scripts/ (nuevo), README.md (sección de demo)

## Interfaces que cambio y que afectan a otros
- El frontend se lanza con `npm run dev` dentro de app/ y recibe `VITE_API_URL=http://localhost:8000` (y `VITE_WS_URL`). **Conso: confirmar que app/ usa esos nombres** (o decirme cuáles)

## Bloqueos y avisos
- El frontend aún no está en main: el script lo salta si no existe app/package.json
