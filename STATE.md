# STATE: marcelo/perf

- **Actualizado:** 22:31 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 2 · optimizar la simulación en vivo
- **Estado:** en curso
- **Objetivo:** que `/trip` y la copia del estado no se pongan más lentos con el tiempo (hoy: 0,7 s a los 30 min → 2,8 s a las 2 h)

## Hecho
- Diagnóstico: los vehículos terminados nunca se borran (17 656 en memoria a las 2 h) y `deepcopy` copia todo

## En curso / sigue
- Purga opcional de vehículos terminados (`sim.purge_completed_s`), con contadores para que `summary()` no cambie
- `Simulation.copy()` propia (sin deepcopy de lo que no cambia), con tests de equivalencia contra deepcopy
- La API activa la purga (1 línea en `SimManager.start`)

## Archivos y carpetas que toco
- sim/engine.py, sim/scenario.py (summary), api/main.py (solo 1 línea en SimManager.start), tests/test_perf.py (nuevo)

## Interfaces que cambio y que afectan a otros
- ninguna en el contrato. **Conso:** tu demo-recorte toca /trip en api/main.py; mi cambio es otra función (start), no deberían chocar
- **Mario:** si tu dosificación toca sim/engine.py, avísame (yo cambio copy() y run())

## Bloqueos y avisos
- Pendiente aparte (no en esta PR): la carrera entre /trip (hilo) y el bucle en vivo, que coordino con Conso porque su rama ya hace /trip async
