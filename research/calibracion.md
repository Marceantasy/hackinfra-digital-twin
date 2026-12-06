# Calibración: velocidades observadas vs. simuladas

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
3. En el barrido actual (`research/resultados-comparacion.md`), la fila de 50 % es la de la punta realista. Ahí, sobre Irarrázaval, la ambulancia pasa de **54 s de demora a 5–6 s** con prioridad o ruteo + prioridad. El 433 s → 6 s corresponde a la condición saturada.

**Limitaciones:** las referencias son de ciudad o de otros corredores, no aforos de Irarrázaval. La calibración es por velocidad media, no por conteos. Los semáforos son de Webster (estimados).
