# STATE: mario/dosificacion

- **Actualizado:** 23:45 (sáb)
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
- Experimento 1 (frenar entradas) registrado en research/dosificacion.md: sin mejora fiable

## En curso / sigue
- Experimento 2: "vaciado" (alargar el verde de la propia ruta en los k semáforos por delante)

## Archivos y carpetas que toco
- sim/engine.py, sim/emergency.py, sim/metrics.py, sim/dose_sweep.py (nuevo), tests/

## Interfaces que cambio y que afectan a otros
- parámetro opcional `dose` en add_vehicle / inject_vehicle / measure_strategy (apagado por defecto). API y contrato 0006 sin cambios.

## Bloqueos y avisos
- Rama publicada como avance: NO mergear todavía (sin decisión ni critic). Los resultados de la grilla aún no están
