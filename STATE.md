# STATE: marcelo/fix-adelanta

- **Actualizado:** 03:32 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4b · bug de A2 (adelantamiento dibujado entre emergencias)
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que ninguna ambulancia se dibuje delante de otra que va antes en el motor

## Hecho
- Reproducido: base+prioridad 3 frames; base+base+prioridad 34 frames (el motor sí respeta el orden)
- Causa: la regla de orden agrupa por la cuadra del MOTOR; si la de adelante ya cruzó en el motor pero se dibuja atrás, quedan en grupos distintos

## En curso / sigue
- Agrupar por la cuadra DIBUJADA y ordenar por el avance en el motor

## Archivos y carpetas que toco
- sim/frames.py, tests/test_avance_gradual.py

## Interfaces que cambio y que afectan a otros
- ninguna

## Bloqueos y avisos
- ninguno
