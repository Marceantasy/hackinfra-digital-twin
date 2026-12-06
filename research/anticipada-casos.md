# Casos que muestran el beneficio de la `anticipada`

**Fecha:** dom 6 dic 2026 · **Código:** `sim/anticipada_casos.py` · **Tests:** `tests/test_anticipada_casos.py` · **Datos:** `research/anticipada-casos.csv` · **Mecanismo:** `research/mecanismo-anticipada.md`

Cada caso corre la misma emergencia sobre el **mismo estado de tráfico** (decisión 0010), con la ruta fija (sin `ruteo`), para que la única diferencia sea el verde anticipado. Se comparan `prioridad` (decisión 0012), `solo_ruta` (la `anticipada` sin vaciar calles de salida) y `anticipada`. Red real de Irarrázaval, medición a los 1200 s de la punta, motor del 6 dic (con la 0027). Reproducir: `python -m sim.anticipada_casos` (≈11 s).

## Resultados (demora de la emergencia en s / detenciones / cola transversal máxima)

| caso | escenario · semilla · trayecto | `prioridad` | `solo_ruta` | `anticipada` |
|---|---|---|---|---|
| control (sin fila) | calibrado · 4, 5, 6 · O→P | 6,5 / 2 / 9–13 | igual | igual |
| fila en la ruta | general125 · 4, 5, 6 · P→O | 23,1 / 3–5 / 34–45 | 7,1 | 7,1 |
| ambulancia atrapada | general150 · 4 · aleatorio 1 | 269,9 / 9 / 129 | 48,1 / 5 / 113 | 37,6 / 7 / 109 |
| | general150 · 5 · aleatorio 1 | 208,1 / 10 / 124 | 20,5 | 20,5 |
| | general150 · 6 · aleatorio 1 | 79,0 / 10 / 136 | 12,1 | 12,1 |
| vaciado de salidas | general150 · 6 · P→O | 35,1 / 4 / 47 | 32,7 / 5 / 41 | 24,6 / 5 / 51 |

Qué dice cada caso:
1. **Control.** Sin fila, la `anticipada` empata exactamente con la prioridad: no empeora cuando no hay nada que adelantar.
2. **Fila en la ruta.** La demora baja de 23,1 s a 7,1 s (−69 %) y todo el beneficio viene del verde de la ruta (`solo_ruta` = `anticipada`).
3. **Ambulancia atrapada.** Con demanda de 150 %, la prioridad sola deja demoras de 79 a 270 s; la `anticipada` las baja a 12–38 s (de 3 a 7 veces menos).
4. **Vaciado de salidas.** En 2 de 24 casos el vaciado suma sobre el verde de la ruta: 32,7 → 24,6 s (semilla 6, P→O) y 48,1 → 37,6 s (semilla 4, aleatorio 1). **Estos dos casos se eligieron después de mirar el barrido completo**; en los demás el vaciado no cambia nada, así que no es una ventaja general.
5. **Costo en las transversales.** En los casos con ganancia, la cola transversal máxima cambia entre −14 % y +9 % (47 → 51 autos en el peor), y el atraso total del tráfico de fondo entre −8 % y +3 %. No hay traslado del taco medible en estos casos, pero es un promedio de 900 s: no mide la espera máxima de una calle transversal.

## Lo que no se logró: casos sintéticos

Se intentó primero un corredor armado a mano (4 semáforos, fila inyectada en la ruta, calle de salida llena). **No sirve para destacar la `anticipada`**: con el motor actual la prioridad sola ya pasa a la ambulancia (pide el verde al entrar al arco anterior y adelanta a la fila por la 0027), y la demora quedó en 0 a 1,6 s con cualquier política; en un caso la `anticipada` fue peor (1,6 s contra 0,8 s) y las transversales esperaron 40 s en promedio en vez de 4. El beneficio aparece solo cuando hay cadenas de filas y calles llenas en varios cruces seguidos, es decir, en la red real con demanda alta.

## Advertencias

- **Las cifras de `research/agente-algoritmos.csv` están desactualizadas.** Se generaron antes de la 0027 y de G3/G4: la prioridad sola daba 1217 s en `general125`·4·P→O y hoy da 23,1 s. La mejora de la `anticipada` sigue existiendo (7,1 s) pero es de otro orden. Quien cite el informe `informe-agente-vs-deterministas.md` (y el §9 de `mecanismo-anticipada.md`) debe regenerarlo.
- Las demoras de la ruta P→O son idénticas entre semillas (23,1 y 7,1 s): el trayecto está fijo y la fila que lo afecta aparece igual en las tres. Son 3 semillas, no una muestra estadística.
- Todo valor de la `anticipada` sigue siendo `SUPUESTO` (ver el mecanismo, §7).
