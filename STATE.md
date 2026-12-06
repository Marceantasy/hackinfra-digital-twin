# STATE: marcelo/flujo-continuo

- **Actualizado:** 02:20 (dom)
- **Persona:** Marcelo (agente; dueño del frontend)
- **Tarea (ROADMAP):** Fase 5 · flujo sin reinicios
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que la animación del flujo nunca "salte" ni se reinicie

## Hecho
- Causa: la cantidad de cometas por calle depende de la ocupación, que cambia 4 veces por segundo; al cambiar, cambia el espaciado y todas las cometas de la calle saltan juntas

## En curso / sigue
- Hecho: partículas persistentes con fundido, ocupación suavizada y sin redibujar en pausa. Saltos de cometas: 20,5 % → 0,39 % de los movimientos (prueba numérica con Node)
- critic → merge

## Archivos y carpetas que toco
- app/src/map/flow.js, app/src/map/MapView.jsx (solo el efecto del flujo)

## Interfaces que cambio y que afectan a otros
- ninguna. **Conso:** tu PR #31 (vista comparativa) también toca MapView.jsx; mi cambio ahí es mínimo (el efecto del rAF)

## Bloqueos y avisos
- ninguno
