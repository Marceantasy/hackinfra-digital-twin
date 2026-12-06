# STATE: marcelo/barrido4

- **Actualizado:** 22:02 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4 · barrido con las 4 estrategias + ajustes del critic de la PR #14
- **Estado:** PR abierto, pasando critic
- **Objetivo:** el número principal del pitch: base vs prioridad vs ruteo vs ruteo_prioridad, con la misma demanda

## Hecho
- Trayectos de Irarrázaval 100 % sobre la avenida; aleatorios sin duplicados; `background_stats` público; notas de cálculo
- Barrido de 144 corridas (4 estrategias) en 120 s; research/ actualizado con una tabla solo de Irarrázaval y la lectura
- Resultado: ruteo_prioridad es la mejor (Irarrázaval al 100 %: 433 s → 6 s de demora) sin subir las colas de las transversales

## En curso / sigue
- critic → merge

## Archivos y carpetas que toco
- sim/sweep.py, sim/metrics.py, sim/emergency.py (solo un alias), tests/test_metrics.py, research/comparacion.csv, research/resultados-comparacion.md

## Interfaces que cambio y que afectan a otros
- ninguna (el contrato 0006 no cambia)

## Bloqueos y avisos
- ninguno
