# Resultados: comparación de estrategias (barrido)

Generado con `python -m sim.sweep --data /home/mariopedemonte12/dev/hackaton/hackinfra-worktrees/propuesta-vaciado/data --demands 0.5 1.0 1.5 --seeds 1 2 3 4 5 6 7 8 9 --t0 1200` (648 corridas, 164 s de cómputo).

Cada fila promedia trayectos de emergencia (Av. Irarrázaval en ambos sentidos + trayectos aleatorios largos) × semillas. Los deltas son **pareados contra `base`**: misma demanda, misma semilla, mismo trayecto y mismo estado de tráfico. Ventana de medición: 900 s desde que sale la emergencia. Transversales = accesos que llegan a los cruces de la ruta base sin ser parte de ella.

**Cómo se calcula cada columna:**
- *Demora emergencia*: promedio de las que llegaron (puede no ser comparable entre filas si llegaron conjuntos distintos).
- *Δ vs base* (emergencia): **media de las diferencias pareadas**, solo en los pares donde llegaron ambas; las corridas en que alguna no llegó quedan fuera y se cuentan en *No llegaron*. Es la cifra a citar.
- *Δ demora fondo* y *Δ cola transversales* (%): **cociente de sumas** (Σ estrategia / Σ base − 1) sobre todas las corridas del grupo.
- *Δ pendientes fondo* y *Δ cola máx. transversales*: media de las diferencias pareadas.

| Demanda | Estrategia | No llegaron (de n) | Demora emergencia | Δ vs base | Δ demora fondo | Δ pendientes fondo | Cola media transversales | Δ cola transversales | Δ cola máx. transversales | Entradas forzadas |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 % | anticipada_ruteo | 0 de 36 | 6.1 s | -51.1 s | -0.1 % | 0 | 2.61 veh | +0.5 % | +0 veh | 0 |
| 50 % | base | 0 de 36 | 57.1 s | +0 s | +0 % | 0 | 2.59 veh | +0 % | +0 veh | 0 |
| 50 % | base_rojo | 0 de 36 | 21.6 s | -35.6 s | -0.1 % | 0 | 2.59 veh | -0 % | +0 veh | 0 |
| 50 % | prioridad | 0 de 36 | 6.1 s | -51.1 s | -0.2 % | 0 | 2.61 veh | +0.6 % | +0 veh | 0 |
| 50 % | ruteo | 0 de 36 | 43.4 s | -13.8 s | -0 % | 0 | 2.6 veh | +0.1 % | +0 veh | 0 |
| 50 % | vaciado_adaptativo | 0 de 36 | 0.8 s | -56.4 s | -0.5 % | 0 | 2.63 veh | +1.3 % | +0 veh | 0 |
| 100 % | anticipada_ruteo | 0 de 36 | 7.6 s | -79.1 s | +0.3 % | 0.2 | 18.28 veh | +5.6 % | +0.8 veh | 2.2 |
| 100 % | base | 0 de 36 | 86.6 s | +0 s | +0 % | 0 | 17.3 veh | +0 % | +0 veh | 2.3 |
| 100 % | base_rojo | 0 de 36 | 19.3 s | -67.4 s | -0.3 % | -0.8 | 17.31 veh | +0.1 % | +0.1 veh | 2.1 |
| 100 % | prioridad | 0 de 36 | 15.4 s | -71.3 s | +1.1 % | 3.8 | 18.58 veh | +7.4 % | +1.1 veh | 2.3 |
| 100 % | ruteo | 0 de 36 | 55.6 s | -31 s | -0.2 % | -0.8 | 17.34 veh | +0.2 % | +0.1 veh | 2.1 |
| 100 % | vaciado_adaptativo | 0 de 36 | 2.2 s | -84.4 s | -1.5 % | -2.2 | 17.95 veh | +3.8 % | +0.9 veh | 2.1 |
| 150 % | anticipada_ruteo | 0 de 36 | 47.3 s | -457.6 s | +0.3 % | 7.9 | 47.65 veh | -0.1 % | -0.1 veh | 66.9 |
| 150 % | base | 0 de 36 | 504.8 s | +0 s | +0 % | 0 | 47.7 veh | +0 % | +0 veh | 65.6 |
| 150 % | base_rojo | 0 de 36 | 19.5 s | -485.4 s | -0 % | 0.9 | 47.59 veh | -0.2 % | -0.2 veh | 65.6 |
| 150 % | prioridad | 0 de 36 | 49.5 s | -455.3 s | +0.3 % | 6 | 48.15 veh | +0.9 % | +0 veh | 68 |
| 150 % | ruteo | 0 de 36 | 108.4 s | -396.5 s | -0 % | 0.7 | 47.58 veh | -0.2 % | -0.1 veh | 65.7 |
| 150 % | vaciado_adaptativo | 0 de 36 | 13.4 s | -491.4 s | -0.4 % | -8.9 | 47.24 veh | -1 % | -0.8 veh | 66.0 |

Emergencias que no llegaron en 3600 s: 0.

Trayectos (ruta base, % del largo sobre Av. Irarrázaval): Irarrázaval O→P 100.0 %, Irarrázaval P→O 100.0 %, aleatorio 1 22.4 %, aleatorio 2 21.6 %.

Las entradas forzadas son del anti-bloqueo (PR #11) y son una limitación del modelo.
