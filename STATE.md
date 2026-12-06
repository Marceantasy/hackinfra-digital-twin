# STATE: marcelo/luces

- **Actualizado:** 01:30 (dom)
- **Persona:** Marcelo (agente; ahora dueño del frontend)
- **Tarea (ROADMAP):** Fase 5 · luces coherentes: la emergencia nunca se ve pasando en rojo
- **Estado:** en curso
- **Objetivo:** que el mapa muestre el verde de la prioridad y que el dibujo no cruce después de que cambió la luz

## Hecho
- Diagnóstico (33 cruces de ambulancia con luz no verde): 24 = el frontend ignora la prioridad (dibuja el ciclo normal); 9 = el dibujo suavizado cruza 2–3 s tarde

## En curso / sigue
- sim/frames.py: `signals[].preempt_edge` y `preempt_green` en los frames; SmoothFrames cruza a tiempo cuando el motor ya cruzó
- app/src/map/MapView.jsx: `lightState` usa la prioridad (verde al acceso de la emergencia, rojo a los demás)

## Archivos y carpetas que toco
- sim/frames.py, app/src/map/MapView.jsx, decisions/0006 (campos nuevos de los frames), tests/

## Interfaces que cambio y que afectan a otros
- Frames: `signals[]` suma `preempt_edge` (string | null) y `preempt_green` (bool). Solo se agregan campos

## Bloqueos y avisos
- ninguno
