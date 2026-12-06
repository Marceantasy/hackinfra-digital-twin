# STATE: mario/front-casos-anticipada

- **Actualizado:** 08:20 (dom 6 dic)
- **Persona:** Mario
- **Tarea (ROADMAP):** Casos de la `anticipada` en el front
- **Estado:** en curso (PR por abrir)
- **Objetivo:** 3 casos con un clic (control, filas, atrapada) en `app/src/data/scenarios.js`, con la demanda de cada uno.

## Hecho
- Casos agregados y verificados contra la API en vivo; `vite build` OK.

## En curso / sigue
- PR, critic.

## Archivos y carpetas que toco
- app/src/data/scenarios.js

## Interfaces que cambio y que afectan a otros
- ninguna (el escenario puede traer `demand`; `useScenarios` reinicia la simulación con ese multiplicador)

## Bloqueos y avisos
- El front compara contra `ruteo` (0026), no contra la prioridad sola: el aporte aislado está en research/anticipada-casos.md (PR #69).
