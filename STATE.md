# STATE: mario/eta-tolerancia

- **Actualizado:** 04:10 (dom 6 dic)
- **Persona:** Mario (con agente)
- **Tarea (ROADMAP):** Fase 4b · B2 (tolerancia a errores de la ETA ±20 s)
- **Estado:** en curso
- **Objetivo:** que el verde anticipado tolere que la emergencia llegue antes o después de su ETA, y cerrar las observaciones del critic de la PR #36.

## Hecho
- B1 mergeada (PR #36, decisión 0022 en Propuesta): cola de prioridad por cruce, orden por ETA.

## En curso / sigue
- Hecho en la rama: extensión del verde (ETA+30 s), prioridad al llegar si llega antes, obs. 1 y 2 del critic, `eta_error_s`, tests y 0022 (B2).

- Falta: PR y critic. `tests/test_avance_gradual.py` (A2, Marcelo) falla también en `main`.

## Archivos y carpetas que toco
- `sim/engine.py` (adaptativo: `_on_adapt`, `_on_adapt_expire`, `_grant_priority`), `decisions/0022-*.md`, `tests/`.

## Interfaces que cambio y que afectan a otros
- ninguna prevista.

## Bloqueos y avisos
- Marcelo (A1/A2) también toca `sim/engine.py`: coordinar cerca de la cola de prioridad.
