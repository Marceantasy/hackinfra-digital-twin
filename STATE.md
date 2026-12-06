# STATE: marcelo/avance-gradual

- **Actualizado:** 02:55 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4b · A1 avance gradual en calles congestionadas + A2 una emergencia nunca adelanta a otra
- **Estado:** en curso
- **Objetivo:** que los vehículos en fila avancen de forma continua (sin "quieto mucho rato y salto") y que ninguno se dibuje adelantando al de adelante en la misma cuadra

## Hecho
- Diagnóstico A1: la fila descarga 1 auto cada 2 s por pista y los de atrás se reacomodan 7 m de una vez (frenan y arrancan cada vez)

## En curso / sigue
- sim/frames.py (SmoothFrames): fila que "repta" mientras descarga (fracción del intervalo de salida) + regla de orden por cuadra
- Revisar que el motor respete el orden entre emergencias con prioridad (mismo acceso)
- tests/test_avance_gradual.py; medición antes/después

## Archivos y carpetas que toco
- sim/frames.py, sim/engine.py (solo si hace falta para A2), tests/

## Interfaces que cambio y que afectan a otros
- ninguna (formato de frames igual). **Mario:** no toco la lógica de prioridad/vaciado salvo que A2 lo requiera; si es así, aviso antes

## Bloqueos y avisos
- ninguno
