# STATE: mario/prioridad-cruce

- **Actualizado:** 02:55 (dom 6 dic)
- **Persona:** Mario (con agente)
- **Tarea (ROADMAP):** Fase 4b · B1 (dos emergencias que se cruzan) y B2 (tolerancia de ETA ±20 s)
- **Estado:** en curso
- **Objetivo:** que la prioridad semafórica atienda a varias emergencias por cruce sin bloqueos y tolere errores de ETA.

## Hecho
- Claim de B1 y B2 en `main`; worktree creado.

## En curso / sigue
- Decisión 0022 (política de varias emergencias por cruce + tolerancia de ETA), en Propuesta.
- B1: cola de espera de prioridad por cruce en `sim/engine.py` (`_maybe_preempt`, `force_green`, `_release_preempt`, `_on_adapt`).
- B2: verde adelantado si llega antes y extendido (con tope) si llega después.

## Archivos y carpetas que toco
- `sim/engine.py` (prioridad: `preempt`, `_release_preempt`, adaptativo), `decisions/0022-*.md`, `tests/`.

## Interfaces que cambio y que afectan a otros
- Posible: estado "esperando prioridad en X" por emergencia en los frames (lo usa C1 de Conso); se acordará en 0022.

## Bloqueos y avisos
- Marcelo (A1/A2) también toca `sim/engine.py` (descarga de fila y FIFO de emergencias): coordinar cerca de `_release_preempt`.
