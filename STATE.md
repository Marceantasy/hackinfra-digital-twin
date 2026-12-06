# STATE: marcelo/gridlock

- **Actualizado:** 21:04 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 2 · romper los bloqueos circulares por spillback en la red real
- **Estado:** en curso
- **Objetivo:** que la red de Irarrázaval no quede atascada para siempre (hoy, a demanda 100 %, 332 viajes quedan bloqueados después de t≈2100 s)

## Hecho
- Diagnóstico: hay ciclos de arcos llenos que se esperan entre sí (p. ej. e326→e114→e112→e109→…); los 20 bloqueados son por spillback

## En curso / sigue
- Regla anti-bloqueo (como el teleport de SUMO): si la cabeza de una fila lleva > 120 s bloqueada solo por spillback, entra al arco siguiente aunque esté lleno
- Contador `sim.gridlock_releases` para reportarlo como limitación del modelo
- Test que reproduce un ciclo de 4 arcos + verificación en la red real

## Archivos y carpetas que toco
- sim/engine.py, tests/test_gridlock.py (nuevo)

## Interfaces que cambio y que afectan a otros
- ninguna (sin cambios de contrato; solo cambia el comportamiento con spillback largo)

## Bloqueos y avisos
- Mario (ruteo_prioridad) usa el mismo motor: con la red real a demanda alta se va a topar con el bloqueo hasta que se mergee esto
