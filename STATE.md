# STATE: marcelo/flujo

- **Actualizado:** 02:35 (dom)
- **Persona:** Marcelo (agente; dueño del frontend)
- **Tarea (ROADMAP):** Fase 5 · calles como flujo animado
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que la congestión se lea como un fluido: partículas con estela en degradé que muestran el sentido de cada calle, rápidas en calles libres y lentas y densas en las congestionadas

## Hecho
- Diseño: "cometas" sobre cada sentido (desplazados a su derecha), color continuo blanco→amarillo→rojo por ocupación, estela transparente→brillante (sentido)

## En curso / sigue
- Hecho: flow.js + capa 'flujo' en MapView (30 fps, se detiene en pausa); verificado con captura en Edge sin interfaz
- critic → merge

## Archivos y carpetas que toco
- app/src/map/flow.js (nuevo), app/src/map/MapView.jsx (capa de calles + capa de flujo), app/src/App.jsx (prop animate)

## Interfaces que cambio y que afectan a otros
- ninguna (solo frontend; usa los frames tal como están)

## Bloqueos y avisos
- ninguno (PR #29 ya mergeada; rebasado encima)
