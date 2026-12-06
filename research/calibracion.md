# Calibración: velocidades observadas vs. simuladas

**Conclusión:** con la demanda sintética actual (`data/demand.csv`), el modelo tiene **aproximadamente el doble del tráfico real de hora punta**. La velocidad simulada en Av. Irarrázaval se parece a la observada con el **multiplicador ≈ 0,5**. Lo que el barrido llama "100 %" representa una condición extrema (evento o incidente), no una punta normal.

## Velocidades observadas (referencias)
No encontramos una cifra pública específica para Av. Irarrázaval. Usamos referencias de ciudad y de corredores comparables:

| Fuente | Dato | Ámbito |
|---|---|---|
| [TomTom Traffic Index, Santiago](https://www.tomtom.com/traffic-index/city/santiago/) (2025) | Autos en punta: **19,9 km/h** (mañana) y **17,2 km/h** (tarde) | Ciudad completa |
| MTT vía [The Clinic, 19-03-2026](https://www.theclinic.cl/2026/03/19/micros-en-santiago-son-cada-vez-mas-lentas-velocidad-promedio-bajo-a-16-km-h-y-ministro-de-grange-apunta-a-aumento-de-autos-y-menos-capacidad-vial-por-ciclovias/) | Buses en punta: 15–16 km/h (mañana) y 16–17 km/h (tarde) en 2025 | Red de buses RM |
| [Gibson, taller Alameda–Providencia (2016)](https://www.ing.uc.cl/transporte-y-logistica/wp-content/uploads/2016/05/presentacion-jaime-gibson-en-taller-alameda-providencia-mayo-2016.pdf) | Corredor en punta: 18–20 km/h | Eje Alameda–Providencia |
| [UDP, reporte de velocidades (2026)](https://ingenieriayciencias.udp.cl/cms/wp-content/uploads/2026/04/Reporte-Velocidades-1.pdf) | Variaciones de +0,2 a +1,2 km/h en punta según medidas | Santiago |

**Referencia adoptada (`SUPUESTO`):** autos en Av. Irarrázaval en hora punta ≈ **17–20 km/h**.

## Velocidades simuladas (red de Irarrázaval, seed 1, ventana 1200–3000 s, punta)
Se calcula como largo / tiempo en el arco de todos los pasos por arcos de Av. Irarrázaval, y como distancia / tiempo de los viajes completados en la red.

| Multiplicador de demanda | Av. Irarrázaval | Red completa | Pendientes a t = 3000 s | Entradas forzadas |
|---|---|---|---|---|
| 0,25 | 28,4 km/h | 32,4 km/h | 66 | 0 |
| 0,40 | 22,8 km/h | 30,9 km/h | 88 | 0 |
| **0,50** | **21,6 km/h** | 29,7 km/h | 118 | 0 |
| 0,60 | 10,3 km/h | 24,8 km/h | 259 | 2 |
| 0,75 | 10,3 km/h | 24,8 km/h | 359 | 1 |
| 1,00 | 4,5 km/h | 17,7 km/h | 756 | 46 |

- Entre 0,5 y 0,6 la red pasa abruptamente de flujo estable a congestión, con colas que se derraman (spillback). Es el comportamiento típico de una red cerca de su capacidad.
- La red completa es más rápida que la avenida porque incluye calles locales poco cargadas.

## Recomendación (para la tarea "Calibración gruesa")
1. **Escalar la demanda base ×0,5** (o definir punta = 0,5 en la API y el frontend) para que la velocidad en Irarrázaval quede en el rango observado. Ajuste fino: entre 0,5 y 0,55.
2. Presentar los resultados como: **punta realista = 50 %** del barrido actual, y **saturación / evento = 100–150 %**.
3. En el barrido actual (`research/resultados-comparacion.md`), la fila de 50 % es la de la punta realista. Ahí, sobre Irarrázaval, la ambulancia pasa de **54 s de demora a 5–6 s** con prioridad o ruteo + prioridad. El 433 s → 6 s corresponde a la condición saturada.

**Limitaciones:** las referencias son de ciudad o de otros corredores, no aforos de Irarrázaval. La calibración es por velocidad media, no por conteos. Los semáforos son de Webster (estimados).
