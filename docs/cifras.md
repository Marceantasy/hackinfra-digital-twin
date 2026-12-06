# Cifras para la ficha y el pitch

**La propuesta es `vaciado_adaptativo`** (decisión 0029): ruta más corta + verde forzado en cada semáforo de la ruta justo cuando
hace falta (`llegada estimada − fila × headway − margen`, margen 9 s, decisión 0020). Reemplaza a `anticipada_ruteo` (A* + verde
anticipado), que a demanda normal mejoraba menos y en saturación llegaba peor que la referencia.

Fuente única: `research/cifras-ficha-barrido.md` y `research/cifras-ficha.csv`, generados el 6 dic con:

```bash
python -m sim.sweep --data data --demands 0.5 1.0 1.5 --seeds 1 2 3 4 5 6 7 8 9 --t0 1200 \
  --strategies base base_rojo ruteo prioridad vaciado_adaptativo anticipada_ruteo \
  --csv research/cifras-ficha.csv --md research/cifras-ficha-barrido.md
```

Red real de Irarrázaval, 9 semillas × 4 trayectos de ambulancia por demanda (**36 viajes por celda**), mismo estado de tráfico
para todas las estrategias, ventana de 900 s. **Todas las cifras son tiempo total de viaje (`T_real`)**; la demora
(`T_real − T_libre` de la propia ruta) no se usa para comparar porque las rutas difieren.

**La referencia es `base_rojo` (decisión 0028):** un GPS con tráfico (ruta A* con las colas de ahora) cuya ambulancia pasa al
frente de la fila y cruza en rojo tras **8 s** en la línea de detención (`SUPUESTO`, sin fuente). No modela el conflicto con el
tráfico transversal ni el riesgo de accidente: es una referencia exigente. `base` (respeta el semáforo) es el escenario normativo.

## Tiempo total de viaje (s)

| Demanda | `base` (respeta el rojo) | **`base_rojo`** (referencia) | `prioridad` (ruta estática) | `anticipada_ruteo` (A* + verde) | **`vaciado_adaptativo`** | Ahorro vs `base_rojo` | Llega peor en | Ahorro vs `base` |
|---|---|---|---|---|---|---|---|---|
| 50 % | 186,2 | **158,0** | 135,1 | 142,4 | **129,8** | **−28,2 s** (−18 %) | 0 de 36 | −56,4 s |
| **100 % (punta)** | 215,6 | **171,8** | 144,3 | 160,1 | **131,2** | **−40,6 s** (−24 %) | 0 de 36 | −84,4 s |
| 150 % (saturación) | 633,8 | **171,3** | 178,5 | 199,1 | **142,4** | **−28,8 s** (−17 %) | 4 de 36 | −491,4 s |

Medianas de `vaciado_adaptativo`: 109,3 / 109,5 / 111,2 s, contra 138,2 / 163,6 / 158,7 s de `base_rojo`. Máximos: 205 / 220 / 337 s.
GPS con tráfico que **respeta** el rojo (`ruteo`): 179,7 / 208,1 / 260,2 s.

**Cómo citarlo.** Contra un GPS con tráfico que cruza en rojo: *«28 s menos a demanda baja, 41 s a la hora punta y 29 s en
saturación (−17 % a −24 %)»*. Contra una ambulancia que respeta el rojo: *«en saturación 634 s → 142 s»*. Decir siempre contra cuál.

**Por qué esta y no la `anticipada`.** Con la misma muestra, `anticipada_ruteo` mejora 15 / 12 s a demanda baja y normal, pero en
saturación llega **27,8 s peor** que la referencia (10 de 36 viajes peor, máximo 570 s). La prioridad sola (`prioridad`) falla
igual en saturación (+7,2 s, 8 peor): dar verde a lo largo de la ruta no ayuda si las calles de salida están llenas. Lo que
funciona es adelantar el verde a tiempo (vaciar la fila antes de que llegue la ambulancia) con la ruta más corta.

**Límites de esta elección.** (1) Se eligió después de probar seis estrategias; el margen de 9 s viene de las semillas 1–4
(`research/adaptativo.md`) y la validación incluye también 5–9. (2) Usa la ruta estática y la referencia la A*: no van por el
mismo camino; el aporte del verde por sí solo, con la misma ruta corta en ambos, es de 35–55 s (tabla «Cuánto aporta el verde»). (3) 4 de 36 viajes llegan peor en saturación y la pausa de 8 s es un `SUPUESTO`.

### Cuánto aporta el verde por sí solo (misma ruta corta en ambos)

`base_rojo` con la ruta **estática** (la más corta), contra `prioridad` y `vaciado_adaptativo`, que van por esa misma ruta. 36 viajes por
demanda. Fuente: `research/misma-ruta-estatica.csv` (`python research/scripts/misma_ruta_estatica.py`).

| Demanda | `base_rojo` (ruta estática) | `prioridad` | **`vaciado_adaptativo`** | Llega peor en |
|---|---|---|---|---|
| 50 % | 164,7 | 135,1 (−29,6 s) | **129,8 (−34,9 s)** | 0 de 36 |
| 100 % | 168,0 | 144,3 (−23,6 s) | **131,2 (−36,8 s)** | 0 de 36 |
| 150 % | 197,0 | 178,5 (−18,5 s) | **142,4 (−54,6 s)** | 0 de 36 |

Con la misma ruta, el verde adelantado ahorra 35–55 s y **no empeora ningún viaje, ni en saturación**. La referencia con ruta A*
(tabla de arriba) es mejor que la estática en saturación (171,3 s contra 197,0 s): un GPS sí ayuda sin prioridad. Pero ese mismo A* con
prioridad empeora (`adaptativo_ruteo`: +23,1 s contra `base_rojo` A*): por eso la propuesta usa la ruta corta.

### Según la pausa con que la ambulancia cruza en rojo

La pausa (8 s en la referencia) es un `SUPUESTO` sin fuente; la propuesta no depende de ella. Tiempo total contra `base_rojo` (A*), 36 viajes
(`research/ganancia-por-pausa.csv`, `python research/scripts/ganancia_por_pausa.py`):

| Pausa en rojo | 50 % | 100 % | 150 % |
|---|---|---|---|
| 4 s | −23,6 s | −35,3 s | −25,4 s (4 peor) |
| **8 s** (base) | −28,2 s | −40,6 s | −28,8 s (4 peor) |
| 15 s | −36,0 s | −46,7 s | −33,1 s (4 peor) |

La propuesta gana en las tres pausas y demandas, de −23,6 a −46,7 s.

### Calibración del A* de la `anticipada` (probada, desactivada)

Quitar la espera esperada de semáforo del costo del A* y exigir un margen de 30 % para dejar la ruta corta mejoraba a la
`anticipada` (−24 / −25 / −17 s con 6 semillas), pero cambia la ruta respecto del baseline y no se activó. Perillas
`SIGNAL_WAIT_PRIORITY` y `ASTAR_MARGIN` en `sim/emergency.py`; datos en `research/calibrar-astar.csv`.

## Los casos del front (tiempo total en s, semillas 42 / 1 / 2 / 3)

Medidos con la API tal como la usa el front. Un viaje cada uno; **elegidos por mostrar el efecto**.

| Caso | Demanda | `base_rojo` | `vaciado_adaptativo` |
|---|---|---|---|
| Control (sin fila) | 55 % | 179 / 189 / 179 / 132 | 108 / 113 / 108 / 108 |
| Filas en la ruta | 100 % | 244 / 244 / 283 / 244 | 205 / 206 / 205 / 214 |
| Ambulancia atrapada | 150 % | 138 / 138 / 138 / 139 | **187** / 110 / 110 / 111 |

**Con la semilla 42 (la del front), «atrapada» sale 49 s peor.** Con las otras tres semillas gana 27–28 s. Hay que decirlo si se muestra.

## Efecto en el resto del tráfico (¿se traslada la fila?)

Δ de `vaciado_adaptativo` **contra `base_rojo`** (cociente de sumas sobre los 36 viajes; viajes pendientes y cola máxima = media pareada):

| Demanda | Δ demora del fondo | Δ viajes de fondo pendientes | Δ cola transversales | Δ cola máx. transversal |
|---|---|---|---|---|
| 50 % | −0,4 % | 0 | +1,3 % | 0 veh |
| 100 % | −1,3 % | −1,4 | +3,7 % | +0,9 veh |
| 150 % | −0,4 % | **−9,8** | −0,7 % | −0,6 veh |

No traslada la fila: el tráfico de fondo mejora o queda igual, y en saturación quedan unos 10 viajes menos sin completar.
Las colas de las calles transversales suben hasta 3,7 % en la punta.

## Qué quedó desactualizado

- `research/resultados-comparacion.md` y `decisions/0026-referencia-con-trafico.md` traen **24,2 s** para ruteo +
  prioridad a 100 %. Era antes de G3 y G4; con el motor actual son **6,5 s**. La 0026 lleva ahora una nota.
- Las tablas históricas de `research/` siguen siendo del motor de entonces y no se regeneran.

## Límites (para no sobreprometer)

- `base_rojo` usa una pausa de 8 s sin fuente y no modela el conflicto con el tráfico transversal ni el riesgo de accidente.
- El barrido mide cuatro trayectos de ambulancia en un solo sector; no es una muestra de la ciudad.
- Ruteo con tráfico (A* con colas) es un supuesto del GPS de referencia; un GPS real no ve las colas de cada semáforo.
- El efecto de pares y cedas en calles chicas no está validado contra datos de terreno (`SUPUESTO`).
