# Experimento: vaciado + ruteo + agente LLM

**Fecha:** 2026-12-06
**Escenario:** general125 (demanda ×1.25)
**Semillas:** 4, 5
**Trayectos:** Irarrázaval O→P, Irarrázaval P→O, aleatorio 1, aleatorio 2
**Motor:** `sim/agent_compare.py` con `flush=(5, 0.6)` y controller `velum`

## Qué se probó
Tres estrategias: `ruteo_prioridad` (ruteo A* + prioridad semafórica), `vaciado_ruteo` (ruteo + prioridad + vaciado) y `vaciado_agente_ruteo` (ruteo + prioridad + vaciado + agente LLM que decide adelantar verdes).

## Resultados

| semilla | trayecto | ruteo_prioridad | vaciado_ruteo | vaciado_agente_ruteo |
|---|---|---|---|---|
| 4 | Irarrázaval O→P | 6.5 s | 6.5 s | **3.2 s** |
| 4 | Irarrázaval P→O | 159.0 s | 159.0 s | 159.0 s |
| 4 | aleatorio 1 | **NO LLEGA** | **NO LLEGA** | **198.1 s** |
| 4 | aleatorio 2 | 16.2 s | **10.2 s** | 10.5 s |
| 5 | Irarrázaval O→P | 7.5 s | 7.5 s | 7.5 s |
| 5 | Irarrázaval P→O | 4.0 s | 4.0 s | 4.0 s |
| 5 | aleatorio 1 | 565.3 s | 565.3 s | **445.1 s** |
| 5 | aleatorio 2 | 10.7 s | **5.9 s** | 5.9 s |

## Promedios (7 casos donde todas llegaron)

| política | delay_s | stops | no llegó |
|---|---|---|---|
| ruteo_prioridad | 109.9 | 4.0 | 1 |
| vaciado_ruteo | 108.3 | 3.6 | 1 |
| **vaciado_agente_ruteo** | **90.7** | 3.6 | **0** |

## Hallazgos
- **aleatorio 1** es el caso con mayor brecha: `ruteo_prioridad` y `vaciado_ruteo` no llegan (semilla 4) o tardan 565.3 s (semilla 5), mientras que `vaciado_agente_ruteo` llega en 198.1 s y 445.1 s. El agente LLM despeja la ruta que el vaciado fijo no puede.
- **Irarrázaval O→P (4)**: el agente gana (3.2 s vs 6.5 s).
- **aleatorio 2**: el vaciado (10.2 s, 5.9 s) y el agente (10.5 s, 5.9 s) empatan con `ruteo_prioridad` (16.2 s, 10.7 s).
- **Velum Labs** (`inkling-2-mini`): 146 decisiones, 146 llamadas, 0 errores, 69 se apartan de la recomendación.
- El vaciado solo (sin agente) casi no mejora al `ruteo_prioridad` puro: 108.3 s vs 109.9 s en promedio. El agente aporta la mejora real (90.7 s).

## Advertencias
- Solo 2 semillas × 4 trayectos; casos no independientes (comparten semilla y escenario).
- El agente llama a la API cada 10 s simulados; el reloj se detiene mientras el modelo decide (SUPUESTO).
- El vaciado usa k=5, w=0.6 fijos (SUPUESTO).
- Los trayectos son fijos (seed 0); no se probaron trayectos nuevos.

## Reproducir
```bash
python -m sim.agent_compare --policies ruteo_prioridad vaciado_ruteo vaciado_agente_ruteo \
  --seeds 4 5 --trips 0 1 2 3 --scenarios general125
```
