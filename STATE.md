# STATE: mario/eta-tolerancia

- **Actualizado:** 03:20 (dom 6 dic)
- **Persona:** Mario (con agente)
- **Tarea (ROADMAP):** Fase 4b · B2 (tolerancia a errores de la ETA ±20 s)
- **Estado:** en curso
- **Objetivo:** que el verde anticipado tolere que la emergencia llegue antes o después de su ETA, y cerrar las observaciones del critic de la PR #36.

## Hecho
- B1 mergeada (PR #36, decisión 0022 en Propuesta): cola de prioridad por cruce, orden por ETA.

## En curso / sigue
- Observación 1 del critic: un `adapt_expire` viejo no debe soltar un verde nuevo (validar por `start`).
- Observación 2: al recuperar el cruce, recalcular la ETA y cuándo corresponde el verde anticipado.
- B2: adelantar el verde si llega antes; extenderlo hasta un tope si llega después; medir costo en transversales.
- Completar la sección "Tolerancia de la ETA" de la decisión 0022.

## Archivos y carpetas que toco
- `sim/engine.py` (adaptativo: `_on_adapt`, `_on_adapt_expire`, `_grant_priority`), `decisions/0022-*.md`, `tests/`.

## Interfaces que cambio y que afectan a otros
- ninguna prevista.

## Bloqueos y avisos
- Marcelo (A1/A2) también toca `sim/engine.py`: coordinar cerca de la cola de prioridad.
