# E5: retener los afluentes de los arcos llenos (hold and push) — descartado

**Idea (Mario):** mantener en rojo lo que entra a la ruta mientras los semáforos siguientes están en verde, para que el tramo se vacíe sin que se rellene.
**Implementación** (`sim/engine.py`, `_hold_feeders`): encima de `anticipada_ruteo_spill`, mientras se fuerza el verde al final de un arco lleno de la ruta, se corta (`spill_hold` = fracción del verde que se quita, 1 = corte total que vence a 90 s) lo que entra a ese arco desde otros accesos de su cruce de origen. No se toca el acceso de la ruta. Se suelta cuando la emergencia entra al arco o este baja del 40 % de su capacidad. Estrategia `anticipada_ruteo_hold`.

**Medición** (semillas 5-12 × 4 trayectos, `python -m sim.replan_sweep --variants "L0 anticipada_ruteo_spill" "L0 anticipada_ruteo_hold" --hold-factor F`): media / p90 de `t_real_s` y Δ de la demora total de la red contra `anticipada_ruteo_spill`.

| | `spill` | hold 1,0 | hold 0,5 | Δ red hold 1,0 | Δ red hold 0,5 |
|---|---|---|---|---|---|
| `avenida` | 222 / 355 | 224 / 355 (4 peores, 0 mejores) | 221 / 352 | +108 487 s | +35 119 s |
| `entradas` | 192 / 347 | 193 / 347 (3 peores) | 192 / 347 | +102 648 s | +28 716 s |
| `general150` | 214 / 328 | 214 / 328 | 214 / 328 | +16 310 s | −4 190 s |
| `calibrado` | 147 / 228 | 147 / 228 | 147 / 228 | +1 068 s | +39 s |

**Conclusión:** la emergencia no mejora (±2 s, dentro del ruido) y con corte total empeoran 3-4 viajes y la demora de la red sube (≈ +0,4 % en `avenida`). Con corte parcial no cambia nada. Las colas transversales casi no se mueven (49,1 → 49,2), pero el costo en la red no se compensa con ninguna ganancia. Coincide con la dosificación (0018, `research/dosificacion.md`): retener entradas no baja la fila de la ruta, que solo baja con verde aguas abajo, y eso ya lo hace el verde propagado (0024). **Descartado.**

No se validó con otras semillas porque no mejoró nada en las de ajuste. Datos: `hold-f1.0.csv`, `hold-f0.5.csv`.
