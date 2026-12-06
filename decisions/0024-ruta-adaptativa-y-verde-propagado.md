# 0024: Verde propagado contra el spillback, replanificación y aviso previo (E4)

- **Fecha / hora:** dom 6 dic, ~06:30
- **Estado:** Aceptada (solo en el motor y en `research/`; la API y el frontend no cambian)
- **Quién decide:** Mario

## Contexto
En bloqueo (`avenida`, `entradas`, ~2× la punta real) `ruteo_prioridad` deja 3-5 de 32 emergencias sin llegar en 3600 s. La decisión 0023 expone `anticipada_ruteo` (A* + prioridad + la regla de verde anticipado de `sim/agent.py`), que ya las resuelve. Esta decisión mide tres ideas nuevas contra ella.

## Opciones probadas (`research/replan/`, 5 escenarios × semillas 5-12 × 4 trayectos; validadas con las semillas 1-4 y 13-16)
1. **`adaptativo_ruteo`**: ruta A* + verde anticipado del motor (0020, `Vehicle.adapt`). Es otro mecanismo que la regla de la 0023.
2. **Verde propagado** (`spill=True`; idea de Mario): cada `SPILL_S` = 10 s, si uno de los `SPILL_K` = 4 arcos siguientes de la ruta está lleno, se fuerza el verde al final de ese arco para que se vacíe (la fila no avanza con verde si no hay espacio aguas abajo). No se repite en el mismo cruce antes de `ADAPT_MAX_S + SPILL_COOLDOWN_S`.
3. **Replanificar en el camino** (`replan`): A* otra vez al llegar a cada línea y cada 30 s en fila.
4. **Aviso previo** (`lead_s`): la emergencia sale `lead_s` después del aviso y el verde anticipado del motor se programa desde el aviso.

## Resultados (media en s con 3600 s para las que no llegan; "no llegó" de 32)
| | `ruteo_prioridad` | `anticipada_ruteo` (0023) | `adaptativo_ruteo` | `adaptativo_ruteo_spill` | **`anticipada_ruteo_spill`** |
|---|---|---|---|---|---|
| `avenida` | 743 (5) | 226 (0), p90 407 | 302 (0), p90 774 | 264 (0), p90 562 | **222 (0), p90 355** |
| `entradas` | 606 (4) | 205 (0) | 429 (2) | 253 (0) | **194 (0)** |
| `calibrado` | 154 | 150 | 145 | 145 | 150 |
| `general150` | 218 | 215 | 217 | 217 | 215 |

- **La regla de la 0023 sigue siendo la mejor base.** `anticipada_ruteo` le gana a `adaptativo_ruteo(_spill)` en bloqueo (`avenida` 226 contra 302 y 264 s; p90 407 contra 774 y 562). En un primer análisis (sin compararla) se había presentado `adaptativo_ruteo_spill` como la mejor: no lo es.
- **El verde propagado sí suma, poco:** `anticipada_ruteo_spill` mejora a `anticipada_ruteo` en `avenida` (−4 s de media, p90 407 → 355), `entradas` (−12 s) y `calibrado`; con las semillas de validación, −10 s, −4 s y −0,5 s. Mejoran más viajes (23 de 32 contra 16; en validación 22 contra 15) y ninguno empeora, pero en `entradas` el p90 de validación subió (298 → 312 s). La red no empeora (Δ red ≤ 0). El efecto es chico y con 32 viajes por celda está cerca del ruido.
- **Replanificación: sin ganancia fiable.** Con los umbrales por defecto (15 %, 20 s) casi nunca se activa (0-2 veces en 1 440 corridas). Con umbrales sensibles (3 %, 5 s) mejora `entradas` en las semillas de ajuste (2 → 0 sin llegar) y empeora en las de validación (+57 s, 3 casos peor).
- **Aviso previo (60 s):** efecto pequeño y mixto; empeora el `vaciado_adaptativo` estático. `LEAD_S = 0`. SUPUESTO sin fuente.

## Decisión
- La API y el frontend **no cambian**: el enum de `strategy` sigue siendo el de la 0023 (`base | anticipada_ruteo | agente_ruteo`). Las estrategias nuevas (`ruteo_replan`, `ruteo_prioridad_replan`, `adaptativo_ruteo`, `adaptativo_ruteo_replan`, `adaptativo_ruteo_spill`, `anticipada_ruteo_spill`) existen solo en el motor y en los barridos; si se quiere exponer `anticipada_ruteo_spill` hay que enmendar la 0023 y la 0006.
- Replanificación, aviso previo y verde propagado quedan implementados, apagados por defecto y reproducibles: `python -m sim.replan_sweep`.

## Consecuencias
- `add_vehicle(..., replan=, lead_s=, spill=)` y `inject_vehicle(..., net=, lead_s=)` son opcionales; `run_trip` suma `replans` y `route_taken` y acepta `lead_s`.
- El verde propagado sin `adapt` vence solo a los `ADAPT_MAX_S`; con `adapt` lo suelta el mecanismo de la 0020.
- Con bloqueo total (`avenida`) siguen existiendo viajes de 350-800 s: un arco lleno sin salida no se arregla con semáforos.
- Los parámetros `SPILL_*`, `REPLAN_*` y `LEAD_S` son SUPUESTOS. `delay_s` de una ruta replanificada se mide contra el `t_free` de la ruta final: comparar por `t_real_s`.
