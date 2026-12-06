# 0028: Base realista, la emergencia cruza en rojo

- **Fecha / hora:** dom 6 dic
- **Estado:** Aceptada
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
- **La referencia del pitch pasa a ser `base_rojo`.** `research/cifras-ficha-barrido.md` y `research/cifras-ficha.csv` se regeneraron con ella
  (los números de `base` no cambiaron) y `docs/cifras.md` y `docs/pitch-anticipada.html` se reescribieron contra ella.
- Contra `base_rojo` (pausa de 8 s; con 4 s y 15 s el ahorro en la punta es 16 y 35 s, tabla en `docs/cifras.md`, `research/ganancia-por-pausa.csv`), la `anticipada_ruteo` ahorra ≈ 30 s a 50 % y 100 % (35,8 → 6,0 y 36,4 → 6,5 s) y ≈ 44 s a 150 % (70,8 → 26,4 s). Los
  ~90 s siguen siendo ciertos contra `base`, como segunda cifra, nombrando la base.
- Contra `base_rojo` el ruteo con tráfico sin prioridad no ayuda en la punta (+6 a +10 s) y solo gana en saturación (−8 s).
- Costo en el tráfico de fondo, pareado contra `base_rojo`: a 150 % quedan +29,5 viajes pendientes (+13,8 contra `base`) y +1,0 % de demora.
- `research/resultados-comparacion.md` y las demás tablas de `research/` siguen siendo históricas.
- Pendiente (no hecho): modelar el conflicto transversal, y mostrar `base_rojo` en la UI si el equipo lo quiere.
