# STATE: marcelo/avance-gradual

- **Actualizado:** 03:40 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4b · A1 avance gradual en calles congestionadas + A2 una emergencia nunca adelanta a otra
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que los vehículos en fila avancen de forma continua (sin "quieto mucho rato y salto") y que ninguno se dibuje adelantando al de adelante en la misma cuadra

## Hecho
- SmoothFrames: la fila repta mientras descarga; los que llegan se detienen detrás del anterior (no apilados); regla de orden por cuadra (A2) sin retrocesos
- Fila de prueba: máximo tiempo quieto en verde 6 s → 0,2 s. Red real: adelantamientos dibujados 1413 → 275 (100 %) y 1101 → 161 (130 %)
- Hallazgo: las detenciones largas al 130 % son del MOTOR (spillback real: 747 vehículos ≥60 s sin moverse en 3 min); el dibujo no puede inventar avance
- Para Mario (B1): con `prioridad`, una 2.ª ambulancia en la misma ruta llega 112 s después porque no vuelve a pedir la prioridad
- 100 tests

## En curso / sigue
- critic → merge

## Archivos y carpetas que toco
- sim/frames.py, sim/engine.py (solo si hace falta para A2), tests/

## Interfaces que cambio y que afectan a otros
- ninguna (formato de frames igual). **Mario:** no toco la lógica de prioridad/vaciado salvo que A2 lo requiera; si es así, aviso antes

## Bloqueos y avisos
- ninguno
