# STATE: mario/dosificacion

- **Actualizado:** 00:20 (dom)
- **Persona:** Mario (agente)
- **Tarea (ROADMAP):** Fase 4 · dosificación móvil con "ambulancia futura" (k cruces adelante, radio r por BFS)
- **Estado:** en curso
- **Objetivo:** restringir con anticipación las entradas hacia la ruta de la emergencia y ajustar k, r con simulaciones

## Plan
- F = "ambulancia futura", k cruces adelante en la ruta; BFS de radio r aguas arriba desde F
- En semáforos alcanzados se quita f(d) = f0·e^(-d/lam) del verde del movimiento hacia la ruta (f0=0,8, lam=2, SUPUESTO)
- Se libera cuando la emergencia real pasa; corte total (f=1) vence a los 90 s
- Barrido k=1,2,3,5,8 × r=0..3, demanda 100/150 %, 3 semillas, contra k=0
- Si mejora: decisión nueva, PR con critic y aviso antes de tocar la API; si no, se documenta

## Hecho
- Exp. 1 (frenar entradas): sin mejora fiable → research/dosificacion.md
- Exp. 2 (vaciado, k=5 w=0,6): -93 s en demanda extrema, -5 s en punta calibrada → research/vaciado.md
- Exp. 3 (vaciado + dosificación): no mejora al vaciado solo y sube el atasco → research/combinado.md

## En curso / sigue
- Falta: probar con ruteo_prioridad, decisión nueva, PR con critic, y mostrarlo en la API y el mapa

## Archivos y carpetas que toco
- sim/engine.py, sim/emergency.py, sim/metrics.py, sim/dose_sweep.py (nuevo), tests/

## Interfaces que cambio y que afectan a otros
- parámetros opcionales `dose` y `flush` en add_vehicle / inject_vehicle / measure_strategy (apagado por defecto). API y contrato 0006 sin cambios.

## Bloqueos y avisos
- Rama publicada como avance: NO mergear todavía (sin decisión ni critic). Falta decisión y critic
