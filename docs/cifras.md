# Cifras para la ficha y el pitch

Fuente única: `research/cifras-ficha-barrido.md` (y `research/cifras-ficha.csv`), generado con el motor de `main` el 6 dic
(incluye G3, emergencia adelanta la fila, y G4, prioridad por ETA):

```bash
python -m sim.sweep --data data --demands 0.5 1.0 1.5 --seeds 1 2 3 --t0 1200 \
  --strategies base base_rojo ruteo ruteo_prioridad anticipada_ruteo \
  --csv research/cifras-ficha.csv --md research/cifras-ficha-barrido.md
```

Red real de Irarrázaval, 3 semillas × 4 trayectos de ambulancia por demanda (12 corridas por celda), mismo estado de tráfico
para todas las estrategias, ventana de 900 s. Las 12 llegaron en todos los casos.

**La referencia es `base_rojo` (decisión 0028):** un GPS con tráfico (misma ruta A* que la propuesta) con una ambulancia con sirena que cruza en rojo, como en la realidad. En rojo
pasa al frente de la fila y cruza tras **8 s** en la línea de detención (`SUPUESTO`, sin fuente). No modela el conflicto con el
tráfico transversal, así que es una referencia exigente: favorece a la base y es conservadora para nuestra propuesta.
`base` (respeta el semáforo) queda como segunda cifra, el escenario normativo.

## Dos medidas: tiempo total de viaje y demora

- **Tiempo total (`T_real`)**: cuánto tarda la ambulancia en llegar. Es lo que importa a quien la espera, y la **medida principal**.
- **Demora**: `T_real − T_libre` de la *propia* ruta. No es comparable entre rutas distintas; aquí ambas usan la misma ruta, pero se
  mantiene como dato secundario.

## La referencia es un GPS con tráfico que cruza en rojo (cambio del 6 dic, 12:30)

`base_rojo` calcula ahora su ruta con el **mismo A* con colas** que usa la `anticipada` (como Waze), y en rojo cruza tras la pausa
de 8 s (`SUPUESTO`). Con la configuración por defecto **ambas toman la misma ruta**, así que la diferencia mide solo el algoritmo
(prioridad + verde anticipado), no una ruta distinta. Antes `base_rojo` usaba la ruta estática más corta y la comparación
mezclaba ruta y algoritmo; **las cifras anteriores (−6 s, −19 s, −22 s) quedan reemplazadas por las de abajo**.

## Tiempo total de viaje (s)

Media de 12 viajes por demanda (3 semillas × 4 trayectos), mismo tráfico para cada estrategia. Fuente: `research/cifras-ficha.csv`
(`python -m sim.sweep --strategies base base_rojo ruteo prioridad anticipada_ruteo --csv research/cifras-ficha.csv --md research/cifras-ficha-barrido.md`).

| Demanda | **`base_rojo`** (referencia) | `base` (respeta el rojo) | GPS con tráfico, respeta el rojo (`ruteo`) | **`anticipada_ruteo`** | Ahorro vs `base_rojo` | Viajes donde llega **peor** | Ahorro vs `base` |
|---|---|---|---|---|---|---|---|
| 50 % | **160,6** | 189,5 | 182,2 | **146,0** | **−14,6 s** (−9 %) | 0 de 12 | −43,5 s |
| **100 % (punta)** | **171,2** | 225,8 | 199,1 | **159,2** | **−12,0 s** (−7 %) | 0 de 12 | −66,6 s |
| 150 % (saturación) | **171,0** | 644,4 | 214,6 | **178,1** | **+7,1 s** (+4 %, **peor**) | **3 de 12** | −466,3 s |

Medianas de `T_real` (s): `base_rojo` 138,2 / 163,6 / 158,7; `anticipada_ruteo` 116,5 / 151,5 / 153,1.

**Demora (s):**

| Demanda | `base_rojo` | `base` | `ruteo` | `anticipada_ruteo` |
|---|---|---|---|---|
| 50 % | 20,5 | 60,5 | 42,1 | 6,0 |
| 100 % | 18,4 | 96,8 | 46,3 | 6,5 |
| 150 % | 19,2 | 515,4 | 62,9 | 26,4 |

### Según la pausa con que la ambulancia cruza en rojo

La pausa es un `SUPUESTO` sin fuente; `anticipada_ruteo` no depende de ella. Fuente: `research/ganancia-por-pausa.csv`
(`python research/scripts/ganancia_por_pausa.py`). Ahorro de **tiempo total** contra `base_rojo` (negativo = mejora; entre paréntesis, viajes donde llega peor):

| Pausa en rojo | 50 % | 100 % (punta) | 150 % |
|---|---|---|---|
| 4 s | −10,1 s (0/12) | −6,0 s (0/12) | **+10,6 s, peor** (3/12) |
| **8 s** (base) | −14,6 s (0/12) | −12,0 s (0/12) | **+7,1 s, peor** (3/12) |
| 15 s | −20,9 s (0/12) | −14,0 s (0/12) | +3,9 s, peor (3/12) |

**Cómo citarlo.** Contra una ambulancia que **respeta** el semáforo (`base`): *«a la hora punta llega 67 s antes (−29 %), y en
saturación 466 s antes (644 s → 178 s)»*. Contra un GPS con tráfico que **cruza en rojo** (`base_rojo`): *«12 s antes en la punta
(−7 %) y 15 s en baja demanda; en saturación no mejora (+7 s)»*. Decir siempre contra cuál.

**Lo que se puede sostener.** (1) Contra el escenario normativo la mejora es grande, sobre todo en congestión. (2) Contra la
ambulancia real, con la misma ruta, el ahorro es de 12–15 s a demanda normal y **se pierde en saturación**. (3) La ventaja que no
mide el modelo es llegar sin cruzar en rojo ni depender de que el cruce esté libre.

**Muestras distintas.** Las tablas de esta ficha usan 3 semillas × 4 trayectos (12 viajes por demanda). `research/calibrar-astar.csv`
usa 6 semillas (24 viajes), y su variante «actual» da **+30,8 s a 150 %** (peor en 8 viajes) contra +7,1 s aquí: con más viajes la
propuesta queda peor en saturación. Citar +7,1 s con su muestra, y no descartar que sea optimista.

**Hallazgo: la prioridad con la ruta estática le gana a la `anticipada` a demanda normal.** `prioridad` (ruta estática más corta
+ prioridad semafórica) da 135,0 / 149,1 / 184,8 s, contra 146,0 / 159,2 / 178,1 de la `anticipada`: es mejor a 50 % y 100 %
y peor a 150 %. El A* con colas de la `anticipada` elige a veces un rodeo que cuesta más de lo que ahorra.

### Calibración del A* (probada, **desactivada**)

El costo del A* suma una espera esperada en rojo (r²/(2C)) que sobreestima la espera real y que con prioridad no existe: a veces
descarta la ruta corta por un empate (ej.: 193,8 s contra 192,0 s) y toma un rodeo de 179 s contra 138 s. Se probó (a) no cobrar esa
espera cuando hay prioridad y (b) un margen del 30 % para abandonar la ruta corta. Con ambas, a 6 semillas (24 viajes por
demanda) la `anticipada` mejora contra `base_rojo` en −24 / −25 / −17 s (peor en 0 / 3 / 1 viajes), pero **elige otra ruta que el
baseline**, así que no mide solo el algoritmo. Quedó **desactivada** (`SIGNAL_WAIT_PRIORITY = 1.0`, `ASTAR_MARGIN = 0.0` en `sim/emergency.py`).
Fuente: `research/calibrar-astar.csv`, `research/scripts/calibrar_astar.py`.

## Los casos del front (semilla 42, tiempo total en s)

Medidos con la API tal como la usa el front (`research/` no los guarda; script ad hoc, 6 dic). Misma ruta en ambos métodos.

| Caso | Demanda | `base_rojo` (referencia) | `anticipada_ruteo` | Ahorro | GPS que respeta el rojo (`ruteo`) |
|---|---|---|---|---|---|
| Control (sin fila) | 55 % | 179 | 179 | 0 s | 179 |
| Filas en la ruta | 100 % | 244 | 220 | −24 s | 456 |
| Ambulancia atrapada | 150 % | 138 | 122 | −16 s | 253 |

Con las semillas 1–3 (referencia/propuesta): filas 244/228, 283/220 y 244/227; atrapada −14 a −16 s;
el control va de 0 a −18 s. Son un viaje cada uno, elegidos por mostrar el efecto. Contra el GPS que respeta el rojo la diferencia
es mucho mayor, pero esa ya no es la referencia.

## Efecto en el resto del tráfico (¿se traslada la fila?)

Δ de `anticipada_ruteo` **contra `base_rojo`** (cociente de sumas sobre las 12 corridas; viajes pendientes = media pareada):

| Demanda | Δ demora del fondo | Δ viajes de fondo pendientes | Δ cola transversales | Δ cola máx. transversal |
|---|---|---|---|---|
| 50 % | −0,1 % | 0 | +0,3 % | 0 veh |
| 100 % | +0,4 % | +0,3 | +0,3 % | +0,4 veh |
| 150 % | +0,4 % | **+10,5** | −0,2 % | +0,1 veh |

La prioridad no traslada la fila a otra calle: los cambios son menores a 1 % en demora y colas. En saturación quedan unos **10
viajes de fondo más sin completar** en la ventana de 900 s. Es una media de 12 corridas, sin intervalo de confianza.

## Qué quedó desactualizado

- `research/resultados-comparacion.md` y `decisions/0026-referencia-con-trafico.md` traen **24,2 s** para ruteo +
  prioridad a 100 %. Era antes de G3 y G4; con el motor actual son **6,5 s**. La 0026 lleva ahora una nota.
- Las tablas históricas de `research/` siguen siendo del motor de entonces y no se regeneran.

## Límites (para no sobreprometer)

- `base_rojo` usa una pausa de 8 s sin fuente y no modela el conflicto con el tráfico transversal ni el riesgo de accidente.
- El barrido mide cuatro trayectos de ambulancia en un solo sector; no es una muestra de la ciudad.
- Ruteo con tráfico (A* con colas) es un supuesto del GPS de referencia; un GPS real no ve las colas de cada semáforo.
- El efecto de pares y cedas en calles chicas no está validado contra datos de terreno (`SUPUESTO`).
