# STATE: marcelo/demo-mejoras

- **Actualizado:** 22:40 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 5 · mejoras de `make demo` (observaciones del critic de la #16)
- **Estado:** en pausa (prioridad: optimizar la simulación en vivo)
- **Objetivo:** que la demo falle con mensajes claros en Windows y cierre solo lo que lanzó

## Hecho
- Cambios hechos en scripts/ (falta probar el cierre de demo.sh, abrir la PR y pasar el critic)
- demo.ps1 probado en Windows real: detecta Python 3.14 y crea .venv (pip tarda varios minutos)

## En curso / sigue
- demo.ps1: si py/python es el acceso directo de la Microsoft Store (o < 3.11), error claro con el link a python.org
- demo.sh: permiso de ejecución; cierre por árbol de procesos propio (sin `pkill -f vite`); sin `pip install --upgrade pip`

## Archivos y carpetas que toco
- scripts/demo.sh, scripts/demo.ps1

## Interfaces que cambio y que afectan a otros
- ninguna

## Bloqueos y avisos
- ninguno
