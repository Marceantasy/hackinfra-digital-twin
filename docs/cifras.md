# Cifras para la ficha y el pitch

Fuente única: `research/cifras-ficha-barrido.md` (y `research/cifras-ficha.csv`), generado con el motor de `main` el 6 dic
(incluye G3, emergencia adelanta la fila, y G4, prioridad por ETA):

```bash
python -m sim.sweep --data data --demands 0.5 1.0 1.5 --seeds 1 2 3 --t0 1200 \
  --strategies base ruteo ruteo_prioridad anticipada_ruteo \
  --csv research/cifras-ficha.csv --md research/cifras-ficha-barrido.md
```

Red real de Irarrázaval, 3 semillas × 4 trayectos de ambulancia por demanda (12 corridas por celda), mismo estado de tráfico
para todas las estrategias, ventana de 900 s. Las 12 llegaron en todos los casos.

## Demora de la emergencia (s) y desglose

| Demanda | Base (GPS sin tráfico) | Ruteo con tráfico, sin prioridad | Ruteo + prioridad (`anticipada_ruteo`) | Mejora total vs base | …de la cual, ruteo | …de la cual, prioridad |
|---|---|---|---|---|---|---|
| 50 % | 60,5 | 42,1 | 6,0 | −54,6 s | −18,4 s (34 %) | −36,2 s (66 %) |
| **100 % (punta)** | **96,8** | **46,3** | **6,5** | **−90,3 s** | **−50,5 s (56 %)** | **−39,8 s (44 %)** |
| 150 % (saturación) | 515,4 | 62,9 | 26,4 | −489,1 s | −452,5 s (93 %) | −36,6 s (7 %) |

Los porcentajes del desglose son cálculo propio sobre las medias de la tabla del barrido. `ruteo_prioridad` y
`anticipada_ruteo` dan lo mismo en el barrido (la segunda es la estrategia de la demo).

**Cómo citarlo.** Contra un GPS con tráfico (la referencia de la demo, decisión 0026) la prioridad semafórica aporta
**~40 s** a 100 % de demanda (46,3 → 6,5 s), no los ~90 s contra la base estática. Con la red saturada, casi todo el
ahorro de la base estática es ruteo.

## Efecto en el resto del tráfico (¿se traslada la fila?)

Δ contra `base`, misma demanda y semilla (cociente de sumas, ver el barrido). Se muestran `ruteo` (sin prioridad) y
`anticipada_ruteo` (con prioridad) lado a lado: la diferencia entre ambas es lo que aporta la prioridad; la diferencia con
`base` mezcla además el efecto del ruteo.

| Demanda | Estrategia | Δ demora del fondo | Δ viajes de fondo pendientes | Δ cola transversales | Δ cola máx. transversal |
|---|---|---|---|---|---|
| 50 % | ruteo | −0 % | 0 | +0,1 % | +0 veh |
| 50 % | anticipada_ruteo | −0,2 % | 0 | +0,3 % | +0 veh |
| 100 % | ruteo | −0,5 % | −0,7 | +0,1 % | +0 veh |
| 100 % | anticipada_ruteo | −0,1 % | −0,3 | +0,3 % | +0,4 veh |
| 150 % | ruteo | −0 % | +3,5 | −0,5 % | −0,5 veh |
| 150 % | anticipada_ruteo | +0,4 % | **+13,8** | −0,7 % | −0,6 veh |

A 50 % y 100 % los cambios son menores a 1 % del tráfico de fondo: la prioridad no traslada la fila a otra calle. **A 150 %
(saturación) hay una señal:** con prioridad quedan +13,8 viajes de fondo sin completar contra `base`, frente a +3,5 sin
prioridad, así que unos 10 viajes más quedan pendientes por la prioridad (resta de las dos medias; la ventana es de 900 s).
La demora media y las colas transversales siguen dentro de ±1 %, pero conviene decir que en saturación la prioridad sí
cuesta algo al tráfico de fondo. Es una media de 12 corridas, sin intervalo de confianza.

## Qué quedó desactualizado

- `research/resultados-comparacion.md` y `decisions/0026-referencia-con-trafico.md` traen **24,2 s** para ruteo +
  prioridad a 100 %. Era antes de G3 y G4; con el motor actual son **6,5 s**. La 0026 lleva ahora una nota.
- Las tablas históricas de `research/` siguen siendo del motor de entonces y no se regeneran.

## Límites (para no sobreprometer)

- El barrido mide cuatro trayectos de ambulancia en un solo sector; no es una muestra de la ciudad.
- Ruteo con tráfico (A* con colas) es un supuesto del GPS de referencia; un GPS real no ve las colas de cada semáforo.
- El efecto de pares y cedas en calles chicas no está validado contra datos de terreno (`SUPUESTO`).
