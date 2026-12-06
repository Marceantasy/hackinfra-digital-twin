# STATE: marcelo/calibracion

- **Actualizado:** 00:27 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 2 · calibración de la demanda
- **Estado:** en curso
- **Objetivo:** que el 100 % del slider sea la hora punta real (Av. Irarrázaval a 17–20 km/h), sin que la demo arranque saturada

## Hecho
- Diagnóstico en research/calibracion.md: la demanda actual es ~2× la real (×0,50–0,55)

## En curso / sigue
- Probar TOTAL_VEH_H (hoy 6000) entre 2700 y 3600, regenerando demand.csv **y** signals.json (Webster depende de los flujos)
- Elegir el valor que deja Irarrázaval en 17–20 km/h; regenerar data/; rehacer el barrido y la tabla de research/

## Archivos y carpetas que toco
- data/build_demand.py (TOTAL_VEH_H), data/demand.csv, data/signals.json, research/calibracion.md, research/resultados-comparacion.md, research/comparacion.csv

## Interfaces que cambio y que afectan a otros
- **Cambian los datos de data/** (no el formato): el 100 % pasa a ser la punta real (≈ el 50 % de antes)
- **Mario:** tus análisis "calibrados" con demand_mult ≈ 0,5 pasan a ser demand_mult ≈ 1,0 con los datos nuevos
- **Conso:** el slider no cambia; 100 % deja de verse saturado. data/demo (tu recorte) no se toca

## Bloqueos y avisos
- ninguno
