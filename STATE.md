# STATE: marcelo/calibracion

- **Actualizado:** 01:00 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 2 · calibración de la demanda
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que el 100 % del slider sea la hora punta real (Av. Irarrázaval a 17–20 km/h), sin que la demo arranque saturada

## Hecho
- TOTAL_VEH_H 6000 → 5200; data/demand.csv y data/signals.json regenerados: 100 % = punta real (Irarrázaval 21,4 km/h)
- API en vivo: 1 h punta + 1 h valle y reinicio cada 2 h (estable hasta 6 h probadas)
- research/ regenerado (calibración + barrido); decisión 0019; 63 tests

## En curso / sigue
- critic → merge

## Archivos y carpetas que toco
- data/build_demand.py, data/demand.csv, data/signals.json, api/main.py (SimManager.start/step + LIVE_RESET_S), tests/test_gridlock.py, tests/test_live_demand.py, research/, decisions/0019

## Interfaces que cambio y que afectan a otros
- **Cambian los datos de data/** (no el formato): el 100 % pasa a ser la punta real (≈ el 50 % de antes)
- **Mario:** tus análisis "calibrados" con demand_mult ≈ 0,5 pasan a ser demand_mult ≈ 1,0 con los datos nuevos
- **Conso:** el slider no cambia; 100 % deja de verse saturado. data/demo (tu recorte) no se toca

## Bloqueos y avisos
- ninguno
