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
5. **Costo en las transversales.** En los casos con ganancia, la cola transversal máxima cambia entre −18 % y +9 % (47 → 51 autos en el peor), y el atraso total del tráfico de fondo entre −8 % y +3 %. No hay traslado del taco medible en estos casos, pero es un promedio de 900 s: no mide la espera máxima de una calle transversal.

## Con ruteo libre: lo que rescata y el atasco donde la `anticipada` no tiene palanca

Los casos anteriores fijan la ruta (sin `ruteo`) para aislar el verde anticipado. Un juez puede objetar que, con ruteo inteligente, la ambulancia esquivaría esas filas. Se midió entonces `ruteo_prioridad` (A* con colas y prioridad) contra `anticipada_ruteo` (lo mismo más el verde anticipado), ambas libres de elegir la ruta, en 40 casos (demanda de 125 % y 150 %, semillas 4 a 8, cuatro trayectos). En 29 casos dan lo mismo (diferencia menor a 1 s), en 10 gana la `anticipada_ruteo` (de 1,1 s a no llegar contra llegar) y en 1 pierde por 1,4 s (general150 · 7 · aleatorio 2: 6,1 s contra 7,5 s). Los casos más marcados:

| caso | escenario · semilla · trayecto | `ruteo_prioridad` | `anticipada_ruteo` |
|---|---|---|---|
| rescata | general125 · 4 · aleatorio 1 | no llega en 900 s | 139,8 s |
| rescata | general150 · 7 · aleatorio 1 | 30,5 s | 5,7 s |
| **sin palanca** | general150 · 4 · Irarrázaval P→O | 394,7 s | 394,7 s |

- **El verde anticipado sirve aunque la ambulancia pueda esquivar filas**: en el primer caso es la diferencia entre llegar y no llegar.
- **Existe un atasco que la `anticipada` no resuelve.** No es inevitable para la ambulancia (en la semilla 4 la ruta directa lo evita, ver más abajo; las otras semillas no se probaron con ruta fija), pero sí para estas dos estrategias. En `general150`, Irarrázaval P→O, el viaje con ruteo libre demora 395, 111, 295 y 276 s en las semillas 4, 5, 6 y 7, y la `anticipada` da exactamente lo mismo. En la semilla 4 la ambulancia espera 386 s en un solo punto: el puesto 10 de una fila de 19 autos en Luis Uribe, cuyo cruce **no tiene semáforo**. Sin semáforo no hay verde que anticipar, y los semáforos de más adelante no tienen fila que vaciar. Es un límite de la estrategia: ayuda donde hay semáforos y no donde la fila se forma ante un cruce con ceda el paso.
- Además, en ese trayecto el ruteo con colas elige un desvío de 30 arcos (2,1 km) en vez de los 16 de la ruta directa, y con la ruta fija (semilla 4, `general150`) la misma ambulancia demora 23,1 s con `prioridad` y 2,3 s con `anticipada`. Es decir, el atasco nace del desvío que elige el ruteo con colas, y la ruta directa lo evita. Es una observación: no se investigó por qué elige ese desvío.
- Se dejó este caso en los tests (`test_sin_palanca_la_anticipada_no_cambia_nada`) para no prometer más de lo que la `anticipada` hace; si mejora, el test avisa y hay que actualizar el informe.

## Lo que no se logró: casos sintéticos

Se intentó primero un corredor armado a mano (4 semáforos, fila inyectada en la ruta, calle de salida llena). **No sirve para destacar la `anticipada`**: con el motor actual la prioridad sola ya pasa a la ambulancia (pide el verde al entrar al arco anterior y adelanta a la fila por la 0027), y la demora quedó en 0 a 1,6 s con cualquier política; en un caso la `anticipada` fue peor (1,6 s contra 0,8 s) y las transversales esperaron 40 s en promedio en vez de 4. El beneficio aparece solo cuando hay cadenas de filas y calles llenas en varios cruces seguidos, es decir, en la red real con demanda alta.

## Advertencias

- **Las cifras de `research/agente-algoritmos.csv` están desactualizadas.** Se generaron antes de la 0027 y de G3/G4: la prioridad sola daba 1217 s en `general125`·4·P→O y hoy da 23,1 s. La mejora de la `anticipada` sigue existiendo (7,1 s) pero es de otro orden. Quien cite el informe `informe-agente-vs-deterministas.md` (y el §9 de `mecanismo-anticipada.md`) debe regenerarlo.
- Las demoras de la ruta P→O son idénticas entre semillas (23,1 y 7,1 s): el trayecto está fijo y la fila que lo afecta aparece igual en las tres. Son 3 semillas, no una muestra estadística.
- Todo valor de la `anticipada` sigue siendo `SUPUESTO` (ver el mecanismo, §7).
