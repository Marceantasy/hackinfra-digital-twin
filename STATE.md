# STATE: mario/calibrar-astar

- **Actualizado:** 12:10 (dom 6 dic)
- **Persona:** Mario (agente)
- **Tarea (ROADMAP):** Calibrar el A* de la `anticipada`
- **Estado:** en curso
- **Objetivo:** probar (1) A* sin espera de semáforo cuando hay prioridad y (2) margen para dejar la ruta corta; medir T_real contra `base_rojo`.

## Hecho
- Diagnóstico: costo A* de la ruta corta 193,8 s vs rodeo 192,0 s (empate); real 138 s vs 179 s.

## En curso / sigue
- Perillas `SIGNAL_WAIT_PRIORITY` y `ASTAR_MARGIN` en `sim/emergency.py` (por defecto, comportamiento actual) y script de barrido.

## Archivos y carpetas que toco
- `sim/emergency.py` (solo `dynamic_cost`, `astar_route`, `plan_route`), `research/scripts/`, `tests/`

## Interfaces que cambio y que afectan a otros
- ninguna (valores por defecto sin cambio)

## Bloqueos y avisos
- ninguno
