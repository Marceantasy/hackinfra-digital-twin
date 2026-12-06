# STATE: marcelo/flujo-continuo

- **Actualizado:** 02:05 (dom)
- **Persona:** Marcelo (agente; dueño del frontend)
- **Tarea (ROADMAP):** Fase 5 · flujo sin reinicios
- **Estado:** en curso
- **Objetivo:** que la animación del flujo nunca "salte" ni se reinicie

## Hecho
- Causa: la cantidad de cometas por calle depende de la ocupación, que cambia 4 veces por segundo; al cambiar, cambia el espaciado y todas las cometas de la calle saltan juntas

## En curso / sigue
- app/src/map/flow.js: partículas persistentes por calle (se agregan de a una en el hueco más grande y salen las que están por terminar la cuadra) + ocupación suavizada (filtro exponencial)
- app/src/map/MapView.jsx: no llamar a setComets en pausa (critic de la #30)

## Archivos y carpetas que toco
- app/src/map/flow.js, app/src/map/MapView.jsx (solo el efecto del flujo)

## Interfaces que cambio y que afectan a otros
- ninguna. **Conso:** tu PR #31 (vista comparativa) también toca MapView.jsx; mi cambio ahí es mínimo (el efecto del rAF)

## Bloqueos y avisos
- ninguno
