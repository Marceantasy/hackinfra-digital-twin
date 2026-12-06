# STATE: marcelo/flujo

- **Actualizado:** 02:05 (dom)
- **Persona:** Marcelo (agente; dueño del frontend)
- **Tarea (ROADMAP):** Fase 5 · calles como flujo animado
- **Estado:** en curso
- **Objetivo:** que la congestión se lea como un fluido: partículas con estela en degradé que muestran el sentido de cada calle, rápidas en calles libres y lentas y densas en las congestionadas

## Hecho
- Diseño: "cometas" sobre cada sentido (desplazados a su derecha), color continuo blanco→amarillo→rojo por ocupación, estela transparente→brillante (sentido)

## En curso / sigue
- app/src/map/flow.js (geometría y animación) + capa en MapView + interruptor en el riel

## Archivos y carpetas que toco
- app/src/map/flow.js (nuevo), app/src/map/MapView.jsx (capa de calles), app/src/ui/Rail.jsx (interruptor), app/src/App.jsx

## Interfaces que cambio y que afectan a otros
- ninguna (solo frontend; usa los frames tal como están)

## Bloqueos y avisos
- PR #29 (luces) también toca MapView.jsx en otra parte (lightState)
