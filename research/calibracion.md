# Calibración: velocidades observadas vs. simuladas

> **Calibración aplicada (6 dic, 00:45):** `data/build_demand.py` usa ahora **5200 veh/h** (antes 6000) y `data/demand.csv` y `data/signals.json` se regeneraron, porque Webster recalcula los semáforos con los flujos nuevos. Con eso, **el 100 % del slider es la hora punta real**: Av. Irarrázaval va a **21,4 km/h** (19,4–24,9), contra 17–20 km/h observados. 150 % = saturación.
>
> | Multiplicador (datos calibrados) | Situación | Av. Irarrázaval |
> |---|---|---|
> | 50 % | flujo libre (valle) | 29,0 km/h |
> | **100 %** | **punta real** | **21,4 km/h** |
> | 125 % | congestión fuerte | 11,0 km/h (muy variable: 5,0–17,4) |
> | 150 % | saturación / evento | 5,4 km/h |
>
> **Por qué 5200 y no 3000 (el ×0,5 que sugería el análisis previo):** al regenerar los semáforos con Webster para menos flujo, los ciclos quedan mejor ajustados y la red rinde más. Con 3000 veh/h la avenida va a ~27 km/h, demasiado rápido. Recorriendo los totales entre 2700 y 6000 (3 a 5 semillas), la red tiene un **quiebre de capacidad cerca de 5500 veh/h**: 5000 → 22,7 km/h, 5200 → 21,2, 5300 → 20,9, 5500 → 11,8 (inestable) y 6000 → ~4. Se eligió 5200 por quedar en el rango observado y fuera de la zona inestable.
>
> **Tabla con los datos calibrados** (`python research/scripts/calibracion_velocidades.py`, 3 semillas):
>
> | Multiplicador | Irarrázaval (km/h) | Red (km/h) | Pendientes a t=3000 s | Entradas forzadas | Semillas |
> |---|---|---|---|---|---|
> | 0,50 | 29.0 (28.8–29.5) | 31.6 | 130 | 0 | 3 |
> | 0,75 | 25.9 (24.9–27.1) | 29.1 | 222 | 1 | 3 |
> | **1,00** | 21.4 (19.4–24.9) | 24.5 | 448 | 9 | 3 |
> | 1,25 | 11.0 (5.0–17.4) | 16.5 | 1262 | 90 | 3 |
> | 1,50 | 5.4 (4.9–6.2) | 11.5 | 2428 | 252 | 3 |
>
> El resto de este documento es el **diagnóstico previo** (datos con 6000 veh/h), que se conserva como respaldo.

**Conclusión:** con la demanda sintética actual (`data/demand.csv`), el modelo tiene **aproximadamente el doble del tráfico real de hora punta**. La velocidad simulada en Av. Irarrázaval se parece a la observada con el **multiplicador ≈ 0,50–0,55**. Lo que el barrido llama "100 %" representa una condición extrema (evento o incidente), no una punta normal.

## Velocidades observadas (referencias)
No encontramos una cifra pública específica para Av. Irarrázaval. Usamos referencias de ciudad y de corredores comparables:

| Fuente | Dato | Ámbito |
|---|---|---|
| [TomTom Traffic Index, Santiago](https://www.tomtom.com/traffic-index/city/santiago/) (2025) | Autos en punta: **19,9 km/h** (mañana) y **17,2 km/h** (tarde) | Ciudad completa |
| MTT vía [The Clinic, 19-03-2026](https://www.theclinic.cl/2026/03/19/micros-en-santiago-son-cada-vez-mas-lentas-velocidad-promedio-bajo-a-16-km-h-y-ministro-de-grange-apunta-a-aumento-de-autos-y-menos-capacidad-vial-por-ciclovias/) | Buses en punta: 15–16 km/h (mañana) y 16–17 km/h (tarde) en 2025 | Red de buses RM |
| [Gibson, taller Alameda–Providencia (2016)](https://www.ing.uc.cl/transporte-y-logistica/wp-content/uploads/2016/05/presentacion-jaime-gibson-en-taller-alameda-providencia-mayo-2016.pdf) | Corredor en punta: 18–20 km/h | Eje Alameda–Providencia |
| [UDP, reporte de velocidades (2026)](https://ingenieriayciencias.udp.cl/cms/wp-content/uploads/2026/04/Reporte-Velocidades-1.pdf) | Variaciones de +0,2 a +1,2 km/h en punta según medidas | Santiago |

**Referencia adoptada (`SUPUESTO`):** autos en Av. Irarrázaval en hora punta ≈ **17–20 km/h**.

## Velocidades simuladas (red de Irarrázaval, punta, ventana 1200–3000 s, 3 semillas)
Se reproduce con `python research/scripts/calibracion_velocidades.py`, que toma ~10 s. Muestra la media y, entre paréntesis, el rango de las 3 semillas.

| Multiplicador | Irarrázaval (km/h) | Red (km/h) | Pendientes a t=3000 s | Entradas forzadas | Semillas |
|---|---|---|---|---|---|
| 0,25 | 27.3 (26.1–28.4) | 32.4 | 69 | 0 | 3 |
| 0,40 | 22.4 (20.1–24.3) | 30.8 | 107 | 0 | 3 |
| **0,50** | 20.7 (19.3–21.6) | 29.6 | 133 | 0 | 3 |
| **0,55** | 16.0 (14.4–17.5) | 27.5 | 167 | 1 | 3 |
| 0,60 | 14.4 (10.3–16.6) | 26.8 | 243 | 1 | 3 |
| 0,75 | 8.3 (6.6–10.3) | 23.1 | 359 | 4 | 3 |
| 1,00 | 4.1 (3.9–4.5) | 17.3 | 816 | 58 | 3 |

- Entre 0,5 y 0,75 la red pasa de flujo estable a congestión, con colas que se derraman (spillback). En esa zona el resultado **varía mucho entre semillas** (al 0,60: de 10,3 a 16,6 km/h), por eso se reportan 3 semillas. Una versión anterior de esta tabla usaba una sola semilla y por casualidad daba lo mismo al 0,60 y al 0,75 (10,338 km/h); el critic de la PR #18 lo detectó y la tabla se regeneró.
- La red completa es más rápida que la avenida porque incluye calles locales poco cargadas.

## Recomendación (para la tarea "Calibración gruesa")
1. **Escalar la demanda base ×0,50–0,55** (o definir punta = 0,5 en la API y el frontend). Con ×0,50 la velocidad simulada en Irarrázaval es 20,7 km/h (19,3–21,6) y con ×0,55 es 16,0 km/h (14,4–17,5), mientras la observada es 17–20 km/h.
2. Presentar los resultados como: **punta realista = 50 %** del barrido actual, y **saturación / evento = 100–150 %**.
3. *(Superado por la calibración aplicada: el barrido de `research/resultados-comparacion.md` ya usa los datos calibrados, así que su fila de 100 % es la punta real.)*

**Limitaciones:** las referencias son de ciudad o de otros corredores, no aforos de Irarrázaval. La calibración es por velocidad media, no por conteos. Los semáforos son de Webster (estimados).
