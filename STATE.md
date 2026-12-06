# STATE: marcelo/perf

- **Actualizado:** 22:52 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 2 · optimizar la simulación en vivo
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que `/trip` y la copia del estado no se pongan más lentos con el tiempo (hoy: 0,7 s a los 30 min → 2,8 s a las 2 h)

## Hecho
- Copia propia (871 → 8–30 ms), purga de terminados en vivo (300 s), espera en origen sin reintentos (era el 90 % del costo de /trip)
- /trip: 0,25–0,4 s a las 0,5/1/2 h (antes 0,7 → 2,8 s). Barrido: 120 → 52 s, mismos resultados
- 52 tests; research/ regenerado

## En curso / sigue
- critic → merge
- Aparte: a las 3 h la demanda en vivo satura la red (es de modelo, no de rendimiento): coordinar con Mario

## Archivos y carpetas que toco
- sim/engine.py, sim/scenario.py (summary), sim/emergency.py y sim/metrics.py (1 línea c/u), api/main.py (SimManager.start + constante), tests/test_perf.py, decisions/0010, sim/README.md, research/

## Interfaces que cambio y que afectan a otros
- ninguna en el contrato. **Conso:** tu demo-recorte toca /trip en api/main.py; mi cambio es otra función (start), no deberían chocar
- **Mario:** si tu dosificación toca sim/engine.py, avísame (yo cambio copy() y run())

## Bloqueos y avisos
- Pendiente aparte (no en esta PR): la carrera entre /trip (hilo) y el bucle en vivo, que coordino con Conso porque su rama ya hace /trip async
