# 0028: Base realista, la emergencia cruza en rojo

- **Fecha / hora:** dom 6 dic
- **Estado:** Propuesta
- **Quién decide:** Mario

## Contexto
La `base` (decisión 0002) hace esperar el verde a la emergencia como a cualquier auto. En la realidad una ambulancia con
sirena frena en la línea, verifica el cruce y sigue en rojo. Con la `base` actual la mejora que mostramos (≈ −90 s) se
compara contra una referencia más lenta que la real.

## Opciones consideradas
1. **Solo documentar la limitación:** no cambia números, pero la comparación queda inflada.
2. **Agregar una base realista (`base_rojo`)** y conservar `base` como escenario normativo (respeta el rojo).
3. **Reemplazar `base`:** pierde la referencia que respeta la ley.

## Decisión
Opción 2. Estrategia `base_rojo` (`sim/emergency.py`, `Vehicle.red_run` en `sim/engine.py`):
- Ruta estática, sin prioridad ni control de semáforos, como `base`.
- Al llegar a la cola pasa al frente (los autos se abren, como en 0027; no adelanta a otra emergencia).
- Si el movimiento está en rojo, espera `RED_RUN_S` = 8 s desde la línea de detención y cruza; si el verde llega antes, cruza con él.
- `SUPUESTO`: 8 s, sin fuente. Sensibilidad abajo.
- No modelado: conflicto con el tráfico transversal (el resto no frena ni sufre demora por la emergencia) ni riesgo de accidente.
  Sesga a favor de la base realista, es decir, **en contra** de nuestra propuesta: es una cota conservadora.
- Solo en el motor, como las de la 0024: no cambia la API ni el frontend (0006 y 0023 intactos).

## Resultados
`sim.sweep`, demanda 1,0, semillas 1-3, 12 viajes, demora media de la emergencia (s):

| Pausa | `base` | `base_rojo` | `anticipada_ruteo` | Δ `anticipada` vs `base_rojo` |
|---|---|---|---|---|
| 4 s | 96,8 | 22,9 | 6,5 | −16,4 |
| 8 s | 96,8 | 36,4 | 6,5 | −29,9 |
| 15 s | 96,8 | 41,9 | 6,5 | −35,4 |

## Consecuencias
- El mensaje del pitch cambia: contra una ambulancia que ya cruza en rojo, la `anticipada` ahorra ~16–35 s (no ~90 s), y llega
  sin infringir la luz roja ni depender de que el cruce esté libre. Decirlo así, con la base normativa como segunda cifra.
- Los números de `research/resultados-comparacion.md` y de la hoja `docs/pitch-anticipada.html` siguen siendo contra `base`; no se regeneraron.
- Pendiente (no hecho): modelar el conflicto transversal, y mostrar `base_rojo` en la UI si el equipo lo quiere.
