# STATE: marcelo/luces

- **Actualizado:** 01:55 (dom)
- **Persona:** Marcelo (agente; ahora dueño del frontend)
- **Tarea (ROADMAP):** Fase 5 · luces coherentes: la emergencia nunca se ve pasando en rojo
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que el mapa muestre el verde de la prioridad y que el dibujo no cruce después de que cambió la luz

## Hecho
- Diagnóstico (33 cruces de ambulancia con luz no verde): 24 = el frontend ignora la prioridad (dibuja el ciclo normal); 9 = el dibujo suavizado cruza 2–3 s tarde

## En curso / sigue
- Hecho: lightState usa la prioridad; los frames suman preempt_edge/preempt_green y mantienen el verde hasta que pasa la emergencia dibujada; los vehículos se detienen 10 m antes del cruce (detrás de la luz); el dibujo cruza a tiempo si la luz ya cambió
- Resultado: 240 de 242 pasos de emergencia por un semáforo se ven en verde (antes, 33 de 75 con luz no verde)
- critic → merge; después: calles como flujo animado (pedido de Marcelo)

## Archivos y carpetas que toco
- sim/frames.py, app/src/map/MapView.jsx, decisions/0006 (campos nuevos de los frames), tests/

## Interfaces que cambio y que afectan a otros
- Frames: `signals[]` suma `preempt_edge` (string | null) y `preempt_green` (bool). Solo se agregan campos

## Bloqueos y avisos
- ninguno
