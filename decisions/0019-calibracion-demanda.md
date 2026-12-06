# 0019: Calibración de la demanda y demanda en vivo

- **Fecha:** 2026-12-06
- **Estado:** Aceptada
- **Quién decide:** Marcelo (tarea de calibración), con los datos de `research/calibracion.md`

(Número 0019 para no chocar con la 0018 de la PR #23 de Mario.)

## Contexto
Con 6000 veh/h sintéticos, la red estaba sobresaturada: Av. Irarrázaval a ~4 km/h al "100 %", contra 17–20 km/h observados en punta. La demo arrancaba roja y detenida, y los resultados del pitch salían de un escenario extremo.

## Decisión
1. **`TOTAL_VEH_H = 5200`** en `data/build_demand.py`. Se regeneran `data/demand.csv` y `data/signals.json` (Webster recalcula los semáforos con los flujos nuevos).
   - Al 100 %, Irarrázaval va a **21,4 km/h** (19,4–24,9), dentro del borde alto del rango observado.
   - La red tiene un quiebre de capacidad cerca de 5500 veh/h; 5200 queda fuera de la zona inestable.
   - El slider queda así: **50 % = valle, 100 % = punta real, 150 % = saturación**.
2. **Demanda en vivo (API):** con `period="punta"`, la API corre **1 h de punta seguida de 1 h de valle** y **se reinicia sola cada 2 h** (`LIVE_RESET_S`). Una punta sostenida por horas acumula focos de congestión que no se disuelven. Con el ciclo, la red queda estable de forma indefinida (probado hasta 6 h).

## Consecuencias
- Cambian los números de `research/resultados-comparacion.md`, que se regeneró. En punta real sobre Irarrázaval, la ambulancia tiene **56 s de demora en la base y 6 s con ruteo + prioridad**.
- Los análisis que usaban `demand_mult ≈ 0,5` sobre los datos viejos equivalen ahora a `demand_mult ≈ 1,0`.
- Al final de cada hora de punta la red está cargada: para la demo conviene presentar en la primera media hora del ciclo o en el valle.
- `data/demo/` (el recorte de Conso, decisión 0016) tiene su propia demanda y no cambia.
