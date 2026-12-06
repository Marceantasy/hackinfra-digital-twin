# Experimento 2: vaciado de la ruta (noche del sáb 5 al dom 6 dic)

**Resultado: mejora la emergencia sobre la prioridad semafórica sola, sin aumento medible del atasco.**
Demanda sintética sin calibrar (`SUPUESTO`), red completa de Irarrázaval, comparado contra `prioridad`.

## Mecanismo
En los `k` semáforos por delante, el acceso de la propia ruta alarga cada verde en `w × verde` hasta que la
emergencia cruza (máx. 120 s). La fase que sigue paga el tiempo, conserva al menos 7 s y se mantiene el
despeje (todos `SUPUESTO`). `add_vehicle(..., priority=True, flush=(k, w))`.

## Datos
`vaciado.csv`: k=2,3,5,8,12 × w=0,3; 0,6; 1; 2 × compensación; 4 escenarios × 8 semillas × 4 trayectos
(128 casos, 5248 corridas). Δ pareados contra no vaciar, desde el mismo estado de tráfico.

## Resultados con k=5, w=0,6, sin compensación
| | Valor |
|---|---|
| Demora de la ambulancia | -93 s en promedio (IC 95 % por bootstrap: -137 a -56), -13 % |
| Mediana | -3 s |
| Casos que mejoran / empeoran | 56 % / 2 % |
| Autos en fila: ruta / transversales / red | -0,8 % / -0,2 % / +0,03 % |
| No llegó en 1 h | 28 de 128, igual que sin vaciar |

Por escenario (k=5, w=2): general125 -132 s, avenida -163 s, general150 -43 s, entradas -28 s.

- Sobre w=0,6 casi no hay ganancia extra: manda el verde mínimo de la transversal.
- La compensación no cambia el resultado de la ambulancia; en punta calibrada duplica el aumento de autos en fila
  (+0,9 % contra +0,45 %). Por eso el motor la deja apagada por defecto.

## Advertencias
- La mediana es pequeña: la ganancia grande se concentra en una parte de los viajes.
- Las filas son promedios de 900 s y diluyen un efecto local de pocos minutos; no se midió la espera máxima.
- k y w se eligieron mirando estos mismos datos (todas las combinaciones de k y w mejoran en promedio).
- El intervalo trata los casos como independientes; comparten semillas y escenarios.
- No se probó junto con `ruteo_prioridad` ni contra la dosificación combinada.
- Una versión previa de este experimento usaba el todo rojo como verde extra y daba mejores cifras; se descartó.

## Reproducir
`python -m sim.dose_sweep --flush --seeds 1 2 3 4 5 6 7 8 --k 2 3 5 8 12 --w 0.3 0.6 1 2 --csv research/vaciado.csv`

## Con demanda calibrada (×0,55)
Según `research/calibracion.md`, el "100 %" tiene cerca del doble del tráfico real de punta, así que las cifras de
arriba son de **condiciones extremas** (incidente o evento). En punta calibrada (`vaciado-calibrado.csv`, 32 casos,
k=5, w=0,6): ambulancia **-5 s en promedio** (-26 %, mediana -2 s), mejora 53 % y empeora 0 %; red +0,45 %,
transversales +1,3 %.
