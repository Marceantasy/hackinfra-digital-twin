# 0013: Un worktree por tarea, coordinados con STATE.md

- **Fecha:** 2026-12-05
- **Estado:** Aceptada (modifica la decisión 0001)
- **Quién decide:** Marcelo, Consu, Mario

## Contexto
Trabajamos en paralelo, varias tareas a la vez y con agentes. Cambiar de rama en una sola carpeta mezcla trabajos, y un agente que revisa el código a medio hacer de otro gasta tiempo y saca conclusiones erradas.

## Opciones consideradas
1. **Ramas en un solo clon:** simple, pero una tarea a la vez por carpeta.
2. **Un worktree por tarea con `STATE.md`:** tareas aisladas y un resumen corto de cada una.

## Decisión
- Cada tarea o feature tiene su propio worktree y rama; la carpeta del clon se queda en `main`.
- Cada worktree mantiene un `STATE.md`, y los agentes conocen el trabajo en curso de otros solo a través de él.
- `STATE.md` se versiona en la rama (para verlo desde otro computador) y se borra antes del merge.

## Consecuencias
- `STATE.md` desactualizado significa que los demás trabajan a ciegas.
- Los archivos ignorados (`.env`, `.venv/`, `node_modules/`) se preparan en cada worktree.
- Detalle del flujo en `AGENTS.md`.
