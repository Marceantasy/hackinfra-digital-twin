# 0024: Ruta A* + verde anticipado, verde propagado contra el spillback, replanificación y aviso previo (E4)

- **Fecha / hora:** dom 6 dic, ~06:00
- **Estado:** Aceptada (las estrategias son valores nuevos y aditivos; ninguna cambia lo que hay hoy)
- **Quién decide:** Mario

## Contexto
En bloqueo (`avenida`, `entradas`, ~2× la punta real) `ruteo_prioridad`, la mejor determinista hasta ahora, deja 3-5 de 32 emergencias sin llegar en 3600 s. El `vaciado_adaptativo` (0020) usa la ruta estática y con bloqueo empeora a `ruteo_prioridad`. Nadie había combinado el verde anticipado con la ruta A*.

## Opciones probadas (`research/replan/`, 5 escenarios × 8 semillas × 4 trayectos; validadas con otras 8 semillas)
1. **`adaptativo_ruteo`**: ruta A* con colas + verde anticipado (0020). Sin cambios al motor.
2. **`adaptativo_ruteo_spill`**: la anterior + **verde propagado**: cada `SPILL_S` = 10 s, si un arco de la ruta (hasta `SPILL_K` = 4 por delante) está lleno, se fuerza el verde al final de ese arco para que se vacíe; no se repite en el mismo cruce antes de `ADAPT_MAX_S + SPILL_COOLDOWN_S` (60 + 30 s). Idea de Mario: la fila no avanza con verde si no hay espacio aguas abajo.
3. **Replanificar en el camino** (`*_replan`): A* otra vez al llegar a cada línea y cada 30 s en fila; se cambia si ahorra `REPLAN_MIN_S` y `REPLAN_GAIN` del costo restante.
4. **Aviso previo** (`lead_s`): la emergencia sale `lead_s` después del aviso y el verde anticipado se programa desde el aviso (misma salida para todas las estrategias).

## Resultados (media en s con 3600 s para las que no llegan; "no llegó" de 32)
| | `ruteo_prioridad` | `adaptativo_ruteo` | `+ spill` |
|---|---|---|---|
| `avenida` | 743 (5) | 302 (0) | **264 (0)**, p90 774 → 562 |
| `entradas` | 606 (4) | 429 (2) | **253 (0)** |
| `general150` | 218 (0) | 217 (0) | 217 (0) |
| `calibrado` | 154 (0) | 145 (0) | 145 (0) |

- **Validación con semillas distintas (1-4, 13-16):** `avenida` 698 (5) → 362 (1) → 350 (1); `entradas` 519 (3) → 247 (0) → 232 (0); `calibrado` y `general150` idénticos. El `spill` no empeora ningún caso y no sube la red (Δ red ≤ +0,2 %).
- **Ruta A* + verde anticipado es lo que quita las no-llegadas.** El `vaciado_adaptativo` con ruta estática empeora en bloqueo (`avenida` +429 s contra `ruteo_prioridad`).
- **Replanificación: sin ganancia fiable.** Con los umbrales por defecto (15 %, 20 s) casi nunca se activa (0-2 veces en 1 440 corridas). Con umbrales sensibles (3 %, 5 s) mejora `entradas` en las semillas de ajuste (2 → 0 sin llegar) pero **empeora** en las de validación (+57 s, 3 casos peor). Queda en el motor, fuera de las estrategias recomendadas.
- **Aviso previo (60 s): efecto pequeño y mixto** (mejora `entradas` y `general150` unos 10-80 s y empeora el `vaciado_adaptativo` estático). `LEAD_S = 0` por defecto; es un SUPUESTO sin fuente (tiempo de salida de la base).

## Decisión
- `adaptativo_ruteo_spill` es la mejor determinista en congestión y bloqueo; `adaptativo_ruteo` queda como variante sin verde propagado.
- Replanificación y aviso previo quedan implementados, **apagados** y reproducibles (`python -m sim.replan_sweep`).

## Consecuencias
- Valores nuevos en `strategy` de `POST /trip`: `ruteo_replan`, `ruteo_prioridad_replan`, `adaptativo_ruteo`, `adaptativo_ruteo_replan`, `adaptativo_ruteo_spill`. El contrato (0006) no cambia. `run_trip` suma `replans` y `route_taken`.
- La ETA sigue siendo de velocidad libre (0020, E2): el verde propagado es la reacción cuando esa ETA falla.
- Limitación: con el bloqueo total (`avenida` p90 ~560-770 s) sigue habiendo viajes muy lentos; ningún semáforo arregla un arco lleno que no tiene salida.
- Los parámetros `SPILL_*`, `REPLAN_*` y `LEAD_S` son SUPUESTOS. `delay_s` de una ruta replanificada se mide contra el `t_free` de la ruta final: comparar por `t_real_s`.
