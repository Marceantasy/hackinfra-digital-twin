# STATE: marcelo/make-demo

- **Actualizado:** 22:12 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 5 · `make demo`: levantar la API y el frontend desde cero con un comando
- **Estado:** PR abierto, pasando critic
- **Objetivo:** `make demo` (Linux/macOS/WSL) y `scripts/demo.ps1` (Windows): venv + deps + API + frontend, con URLs al final

## Hecho
- Makefile (demo, demo-mock, api, test, sweep, mocks, clean), scripts/demo.sh y scripts/demo.ps1; sección en el README
- Probado en Linux/WSL: solo API, y API + frontend falso (recibe VITE_API_URL/VITE_WS_URL/--port); Ctrl+C cierra todo
- demo.ps1 sin probar (no hay PowerShell en este PC)

## En curso / sigue
- critic → merge

## Archivos y carpetas que toco
- Makefile, scripts/ (nuevo), README.md (sección de demo)

## Interfaces que cambio y que afectan a otros
- El frontend se lanza con `npm run dev` dentro de app/ y recibe `VITE_API_URL=http://localhost:8000` (y `VITE_WS_URL`). **Conso: confirmar que app/ usa esos nombres** (o decirme cuáles)

## Bloqueos y avisos
- El frontend aún no está en main: el script lo salta si no existe app/package.json
