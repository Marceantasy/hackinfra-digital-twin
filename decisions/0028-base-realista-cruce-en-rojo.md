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
**Corrección (6 dic): la medida es el tiempo total de viaje, no la demora.** La demora es `T_real − T_libre` de la propia ruta; la
`anticipada_ruteo` elige rutas más largas (más `T_libre`), así que su demora sale baja sin que la ambulancia llegue antes. La primera
versión de esta decisión daba «−30 s» y «−82 %» (demora). En tiempo total, 12 viajes por demanda (3 semillas × 4 trayectos):

| Demanda | `base_rojo` | `anticipada_ruteo` | Ahorro | Llega peor en |
|---|---|---|---|---|
| 50 % | 164,7 s | 146,0 s | −18,7 s | 1 de 12 |
| 100 % (punta) | 165,4 s | 159,2 s | **−6,1 s** | 5 de 12 |
| 150 % | 199,8 s | 178,1 s | −21,6 s | 5 de 12 |

Con pausa de 4 s, en la punta la `anticipada` llega **7,4 s después**; con 15 s, 11,6 s antes (`research/ganancia-por-pausa.csv`,
`docs/cifras.md`). Contra `base` (respeta el rojo): −43,5 / −66,5 / −466,2 s.

## Consecuencias
- **La referencia del pitch pasa a ser `base_rojo`**, y las cifras se dan en **tiempo total**. `research/cifras-ficha-barrido.md` y
  `research/cifras-ficha.csv` se regeneraron con ella (los números de `base` no cambiaron); `docs/cifras.md` y
  `docs/pitch-anticipada.html` se reescribieron contra ella.
- Contra la ambulancia real el ahorro de tiempo es pequeño (≈ 6 s en la punta) y no mejora el viaje típico (mediana peor: 151,5 s
  contra 132,4 s). La ventaja que sí se sostiene es llegar sin cruzar en rojo y sin depender de que el cruce esté libre, que este
  modelo no mide. Contra `base` la mejora es grande, sobre todo en congestión (644,4 s → 178,1 s).
- Contra `base_rojo` el ruteo con tráfico sin prioridad empeora el tiempo en la punta (+33,7 s) y en baja demanda (+17,5 s).
- Costo en el tráfico de fondo, pareado contra `base_rojo`: a 150 % quedan +29,5 viajes pendientes (+13,8 contra `base`) y +1,0 % de demora.
- `research/resultados-comparacion.md` y las demás tablas de `research/` siguen siendo históricas.
- Pendiente (no hecho): modelar el conflicto transversal; medir si la ruta estática con prioridad (`prioridad`) le gana a
  `base_rojo` en tiempo total; mostrar `base_rojo` en el front si el equipo lo quiere.

## Enmienda (6 dic, 12:30): `base_rojo` usa la ruta A* con tráfico
El baseline pasa a ser un GPS con tráfico (misma ruta A* con colas que la `anticipada`) que cruza en rojo. Así ambos métodos
toman la misma ruta y la diferencia mide solo el algoritmo. Tiempo total, 12 viajes por demanda, pausa de 8 s:

| Demanda | `base_rojo` | `anticipada_ruteo` | Ahorro | Llega peor en |
|---|---|---|---|---|
| 50 % | 160,6 s | 146,0 s | −14,6 s | 0 de 12 |
| 100 % | 171,2 s | 159,2 s | −12,0 s | 0 de 12 |
| 150 % | 171,0 s | 178,1 s | **+7,1 s** | 3 de 12 |

Reemplaza las cifras de la tabla anterior (que usaba la ruta estática). Contra `base` no cambia: −43,5 / −66,6 / −466,3 s.
Se probó calibrar el A* (sin espera de semáforo con prioridad y margen del 30 %): mejora a −24 / −25 / −17 s pero usa otra ruta que el
baseline; quedó **desactivada** (`research/calibrar-astar.csv`). La `prioridad` con ruta estática (135,0 / 149,1 / 184,8 s) supera
a la `anticipada` a demanda normal.

**Turno SAMU (6 dic):** con la referencia `base_rojo` el turno simulado de `test_turno.py` da a la `anticipada` 545 s de tiempo total medio contra 532 s, y p90 de 448 s contra 336 s: no mejora siempre. El test dejó de afirmar `chosen ≤ base`. La API y el front usan ahora `base_rojo` como referencia (enum de `POST /trip` ampliado; avisar a Marcelo y Conso).
