# STATE: marcelo/barrido4

- **Actualizado:** 21:53 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4 · barrido con las 4 estrategias + ajustes del critic de la PR #14
- **Estado:** en curso
- **Objetivo:** el número principal del pitch: base vs prioridad vs ruteo vs ruteo_prioridad, con la misma demanda

## Hecho
- Claim y worktree

## En curso / sigue
- Trayectos de Irarrázaval que sigan la avenida (extremos de la cadena continua más larga por sentido) + % de la ruta sobre la avenida
- Trayectos aleatorios sin duplicados
- `background_stats` público en sim/emergency.py (alias, sin cambiar firma)
- Notas de cálculo en el resumen (cociente de sumas vs media pareada; no llegadas excluidas)
- Correr el barrido y actualizar research/resultados-comparacion.md

## Archivos y carpetas que toco
- sim/sweep.py, sim/metrics.py, sim/emergency.py (solo un alias), tests/test_metrics.py, research/comparacion.csv, research/resultados-comparacion.md

## Interfaces que cambio y que afectan a otros
- ninguna (el contrato 0006 no cambia)

## Bloqueos y avisos
- ninguno
