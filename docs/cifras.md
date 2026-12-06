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

## Demora de la emergencia (s) contra la base realista

| Demanda | **`base_rojo`** (referencia) | `base` (respeta el rojo) | Ruteo con tráfico, sin prioridad | **`anticipada_ruteo`** | **Mejora vs `base_rojo`** | Mejora vs `base` |
|---|---|---|---|---|---|---|
| 50 % | **35,8** | 60,5 | 42,1 | **6,0** | **−29,8 s** | −54,6 s |
| **100 % (punta)** | **36,4** | 96,8 | 46,3 | **6,5** | **−29,9 s** | −90,3 s |
| 150 % (saturación) | **70,8** | 515,4 | 62,9 | **26,4** | **−44,4 s** | −489,1 s |

Deltas pareados (mismo trayecto, semilla y estado de tráfico), calculados sobre `research/cifras-ficha.csv`.
`ruteo_prioridad` y `anticipada_ruteo` dan lo mismo en el barrido (la segunda es la estrategia de la demo).

### Ganancia según la pausa con que la ambulancia cruza en rojo

La pausa (segundos que frena en la línea antes de cruzar) es un `SUPUESTO`, sin fuente. Por eso la ganancia se da como función de
ella. `anticipada_ruteo` no depende de la pausa (6,0 / 6,5 / 26,4 s); lo que cambia es la referencia. Mismas 12 corridas por celda.
Fuente: `research/ganancia-por-pausa.csv`, generado con `python research/scripts/ganancia_por_pausa.py`.

| Pausa en rojo | Demanda | `base_rojo` | `anticipada_ruteo` | **Ganancia** |
|---|---|---|---|---|
| 4 s | 50 % | 21,5 s | 6,0 s | **−15,5 s** (−72 %) |
| 4 s | 100 % | 22,9 s | 6,5 s | **−16,4 s** (−72 %) |
| 4 s | 150 % | 63,4 s | 26,4 s | **−37,0 s** (−58 %) |
| **8 s** (base) | 50 % | 35,8 s | 6,0 s | **−29,8 s** (−83 %) |
| **8 s** (base) | 100 % | 36,4 s | 6,5 s | **−29,9 s** (−82 %) |
| **8 s** (base) | 150 % | 70,8 s | 26,4 s | **−44,4 s** (−63 %) |
| 15 s | 50 % | 40,4 s | 6,0 s | **−34,4 s** (−85 %) |
| 15 s | 100 % | 41,9 s | 6,5 s | **−35,4 s** (−84 %) |
| 15 s | 150 % | 75,9 s | 26,4 s | **−49,5 s** (−65 %) |

**Cómo citarlo.** *«A la hora punta ganamos entre 16 y 35 s contra una ambulancia que cruza en rojo, según cuánto frene en la
luz (4 a 15 s); con 8 s, 30 s (−82 %). Y llegamos sin cruzar en rojo ni depender de que el cruce esté libre.»* Si un juez
pregunta de dónde sale la pausa: es un supuesto, y por eso mostramos el rango. La cifra de ~90 s es contra una ambulancia que
**respeta** el semáforo; si se dice, nombrar esa base.

**Lo que `base_rojo` cambia del desglose.** Contra ella el ruteo con tráfico **no ayuda en la punta**: `ruteo` está 6–10 s peor
a 50 % y 100 % (cambia la ruta pero igual espera el verde). Solo gana en saturación (62,9 vs 70,8 s). Todo el ahorro de la
`anticipada` en la punta viene de la prioridad y el verde anticipado, no del ruteo.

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
