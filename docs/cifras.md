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

**La referencia es `base_rojo` (decisión 0028):** una ambulancia con sirena que cruza en rojo, como en la realidad. Ruta estática;
pasa al frente de la fila y cruza tras **8 s** en la línea de detención (`SUPUESTO`, sin fuente). No modela el conflicto con el
tráfico transversal, así que es una referencia exigente: favorece a la base y es conservadora para nuestra propuesta.
`base` (respeta el semáforo) queda como segunda cifra, el escenario normativo.

## Dos medidas: tiempo total de viaje y demora

- **Tiempo total (`T_real`)**: cuánto tarda la ambulancia en llegar. Es lo que importa a quien la espera, y la **medida principal**.
- **Demora**: `T_real − T_libre` de la *propia* ruta. **No es comparable entre rutas distintas**: la `anticipada` elige rutas más
  largas (A* con colas), que tienen más `T_libre`, así que su demora sale baja aunque la ambulancia no llegue antes. Sirve para
  ver cuánto tiempo pierde en semáforos y filas, no para decir cuánto ahorra.

*Corrección (6 dic):* las versiones anteriores de este documento y de la hoja del pitch daban «−30 s» y «−82 %» contra `base_rojo`.
Eran diferencias de **demora**, no de tiempo de viaje. En tiempo total el ahorro en la punta es de unos 6 s.

## Tiempo total de viaje (s)

Media de 12 viajes por demanda (3 semillas × 4 trayectos), mismo tráfico para cada estrategia.

| Demanda | **`base_rojo`** (referencia) | `base` (respeta el rojo) | Ruteo con tráfico, sin prioridad | **`anticipada_ruteo`** | Ahorro vs `base_rojo` | Viajes donde llega **peor** que `base_rojo` | Ahorro vs `base` |
|---|---|---|---|---|---|---|---|
| 50 % | **164,7** | 189,5 | 182,2 | **146,0** | **−18,7 s** (−11 %) | 1 de 12 | −43,5 s |
| **100 % (punta)** | **165,4** | 225,8 | 199,1 | **159,2** | **−6,1 s** (−4 %) | **5 de 12** | −66,5 s |
| 150 % (saturación) | **199,8** | 644,4 | 214,6 | **178,1** | **−21,6 s** (−11 %) | **5 de 12** | −466,2 s |

Medianas de `T_real` (s): `base_rojo` 132,4 / 132,4 / 140,4; `anticipada_ruteo` 116,5 / **151,5** / 153,1. **En la punta la mediana de
la `anticipada` es peor** que la de `base_rojo`: gana por unos pocos viajes largos, no en el viaje típico.

**Demora (s)**, para comparar con las versiones anteriores y con `research/cifras-ficha-barrido.md`:

| Demanda | `base_rojo` | `base` | `ruteo` | `anticipada_ruteo` |
|---|---|---|---|---|
| 50 % | 35,8 | 60,5 | 42,1 | 6,0 |
| 100 % | 36,4 | 96,8 | 46,3 | 6,5 |
| 150 % | 70,8 | 515,4 | 62,9 | 26,4 |

### Según la pausa con que la ambulancia cruza en rojo

La pausa (segundos que frena en la línea antes de cruzar) es un `SUPUESTO`, sin fuente. `anticipada_ruteo` no depende de ella.
Fuente: `research/ganancia-por-pausa.csv`, generado con `python research/scripts/ganancia_por_pausa.py`.
Ahorro de **tiempo total** de la `anticipada` contra `base_rojo` (negativo = mejora; entre paréntesis, viajes donde llega peor):

| Pausa en rojo | 50 % | 100 % (punta) | 150 % |
|---|---|---|---|
| 4 s | −4,4 s (1/12) | **+7,4 s, peor** (5/12) | −14,2 s (5/12) |
| **8 s** (base) | −18,7 s (1/12) | −6,1 s (5/12) | −21,6 s (5/12) |
| 15 s | −23,3 s (1/12) | −11,6 s (3/12) | −26,7 s (3/12) |

**Con una pausa de 4 s, en la punta la `anticipada` llega más tarde que una ambulancia que cruza en rojo.**

**Cómo citarlo.** Contra una ambulancia que **respeta** el semáforo (`base`): *«a la hora punta llega 66 s antes (−29 %), y en
saturación 466 s antes (644 s → 178 s)»*. Contra una que **cruza en rojo** (`base_rojo`): *«unos 6 s antes en la punta, 19 s
en baja demanda y 22 s en saturación; el beneficio no es tiempo sino llegar sin cruzar en rojo»*. Decir siempre contra cuál, y que
en la punta no mejora el viaje típico.

**Lo que se puede sostener.** (1) Contra el escenario normativo (respeta el rojo) la mejora es grande, sobre todo en congestión.
(2) Contra la ambulancia real el ahorro de tiempo es pequeño y depende de la pausa. (3) La ventaja de la propuesta contra una
ambulancia real es otra: **no cruza en rojo ni depende de que el cruce esté libre**, algo que el modelo no valora (no mide el
conflicto con el tráfico transversal ni el riesgo de accidente).

**Posible mejora, sin medir:** la `anticipada` combina ruta A* y prioridad. Con la ruta estática más corta y la prioridad
(`prioridad`) podría ganarle a `base_rojo` en tiempo total; falta medirlo.

## Efecto en el resto del tráfico (¿se traslada la fila?)

Δ de `anticipada_ruteo` **contra `base_rojo`** (cociente de sumas sobre las 12 corridas; viajes pendientes = media pareada):

| Demanda | Δ demora del fondo | Δ viajes de fondo pendientes | Δ cola transversales | Δ cola máx. transversal |
|---|---|---|---|---|
| 50 % | −0,1 % | 0 | +0,4 % | +0 veh |
| 100 % | −0,1 % | −0,2 | +0,4 % | +0,4 veh |
| 150 % | **+1,0 %** | **+29,5** | −0,4 % | −0,1 veh |

A 50 % y 100 % los cambios son menores a 1 % del tráfico de fondo: la prioridad no traslada la fila a otra calle. **A 150 %
(saturación) hay una señal más fuerte que contra `base`** (+13,8 pendientes): `base_rojo` despeja el tráfico de fondo mejor
que `base` (deja 15,7 viajes pendientes menos), así que contra ella la prioridad cuesta unos **30 viajes de fondo sin completar**
en la ventana de 900 s, con la demora media y las colas transversales aún dentro de ±1 %. Hay que decirlo: en saturación la
prioridad sí cuesta algo al tráfico de fondo. Es una media de 12 corridas, sin intervalo de confianza.

## Qué quedó desactualizado

- `research/resultados-comparacion.md` y `decisions/0026-referencia-con-trafico.md` traen **24,2 s** para ruteo +
  prioridad a 100 %. Era antes de G3 y G4; con el motor actual son **6,5 s**. La 0026 lleva ahora una nota.
- Las tablas históricas de `research/` siguen siendo del motor de entonces y no se regeneran.

## Límites (para no sobreprometer)

- `base_rojo` usa una pausa de 8 s sin fuente y no modela el conflicto con el tráfico transversal ni el riesgo de accidente.
- El barrido mide cuatro trayectos de ambulancia en un solo sector; no es una muestra de la ciudad.
- Ruteo con tráfico (A* con colas) es un supuesto del GPS de referencia; un GPS real no ve las colas de cada semáforo.
- El efecto de pares y cedas en calles chicas no está validado contra datos de terreno (`SUPUESTO`).
