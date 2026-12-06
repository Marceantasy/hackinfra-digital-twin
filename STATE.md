# STATE: marcelo/gridlock

- **Actualizado:** 21:10 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 2 · romper los bloqueos circulares por spillback en la red real
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que la red de Irarrázaval no quede atascada para siempre (hoy, a demanda 100 %, 332 viajes quedan bloqueados después de t≈2100 s)

## Hecho
- Diagnóstico: hay ciclos de arcos llenos que se esperan entre sí (p. ej. e326→e114→e112→e109→…); los 20 bloqueados son por spillback

- Regla anti-bloqueo implementada (120 s bloqueado por spillback ⇒ entrada forzada) + `sim.gridlock_releases`
- Tests: anillo de 4 arcos bloqueado sin la regla y desbloqueado con ella; red real drena por completo. 39 passed
- Red real, 100 %: 2528/2528 viajes completados (13 entradas forzadas); 150 %: sigue drenando (95 forzadas)

## En curso / sigue
- critic → merge

## Archivos y carpetas que toco
- sim/engine.py, tests/test_gridlock.py (nuevo)

## Interfaces que cambio y que afectan a otros
- ninguna (sin cambios de contrato; solo cambia el comportamiento con spillback largo)

## Bloqueos y avisos
- Mario (ruteo_prioridad) usa el mismo motor: con la red real a demanda alta se va a topar con el bloqueo hasta que se mergee esto
