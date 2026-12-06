# Resultados: comparación de estrategias (barrido)

Generado con `python -m sim.sweep --data /home/mariopedemonte12/dev/hackaton/hackinfra-worktrees/calibrar-astar/data --demands 0.5 1.0 1.5 --seeds 1 2 3 --t0 1200` (180 corridas, 44 s de cómputo).

Cada fila promedia trayectos de emergencia (Av. Irarrázaval en ambos sentidos + trayectos aleatorios largos) × semillas. Los deltas son **pareados contra `base`**: misma demanda, misma semilla, mismo trayecto y mismo estado de tráfico. Ventana de medición: 900 s desde que sale la emergencia. Transversales = accesos que llegan a los cruces de la ruta base sin ser parte de ella.

**Cómo se calcula cada columna:**
- *Demora emergencia*: promedio de las que llegaron (puede no ser comparable entre filas si llegaron conjuntos distintos).
- *Δ vs base* (emergencia): **media de las diferencias pareadas**, solo en los pares donde llegaron ambas; las corridas en que alguna no llegó quedan fuera y se cuentan en *No llegaron*. Es la cifra a citar.
- *Δ demora fondo* y *Δ cola transversales* (%): **cociente de sumas** (Σ estrategia / Σ base − 1) sobre todas las corridas del grupo.
- *Δ pendientes fondo* y *Δ cola máx. transversales*: media de las diferencias pareadas.

| Demanda | Estrategia | No llegaron (de n) | Demora emergencia | Δ vs base | Δ demora fondo | Δ pendientes fondo | Cola media transversales | Δ cola transversales | Δ cola máx. transversales | Entradas forzadas |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 % | anticipada_ruteo | 0 de 12 | 6.0 s | -54.6 s | -0.2 % | 0 | 2.65 veh | +0.3 % | +0 veh | 0 |
| 50 % | base | 0 de 12 | 60.5 s | +0 s | +0 % | 0 | 2.64 veh | +0 % | +0 veh | 0 |
| 50 % | base_rojo | 0 de 12 | 20.5 s | -40 s | -0 % | 0 | 2.64 veh | -0.1 % | +0 veh | 0 |
| 50 % | prioridad | 0 de 12 | 6.0 s | -54.5 s | -0.3 % | 0 | 2.66 veh | +0.7 % | +0 veh | 0 |
| 50 % | ruteo | 0 de 12 | 42.1 s | -18.4 s | -0 % | 0 | 2.64 veh | +0.1 % | +0 veh | 0 |
| 100 % | anticipada_ruteo | 0 de 12 | 6.5 s | -90.3 s | -0.1 % | -0.3 | 21.64 veh | +0.3 % | +0.4 veh | 3.4 |
| 100 % | base | 0 de 12 | 96.8 s | +0 s | +0 % | 0 | 21.57 veh | +0 % | +0 veh | 3.7 |
| 100 % | base_rojo | 0 de 12 | 18.4 s | -78.3 s | -0.5 % | -0.7 | 21.58 veh | +0.1 % | +0 veh | 3.3 |
| 100 % | prioridad | 0 de 12 | 20.1 s | -76.7 s | +0.8 % | 8.5 | 22.25 veh | +3.2 % | +1.5 veh | 3.8 |
| 100 % | ruteo | 0 de 12 | 46.3 s | -50.5 s | -0.5 % | -0.7 | 21.6 veh | +0.1 % | +0 veh | 3.3 |
| 150 % | anticipada_ruteo | 0 de 12 | 26.4 s | -489.1 s | +0.4 % | 13.8 | 47.74 veh | -0.7 % | -0.6 veh | 67.8 |
| 150 % | base | 0 de 12 | 515.4 s | +0 s | +0 % | 0 | 48.07 veh | +0 % | +0 veh | 66.6 |
| 150 % | base_rojo | 0 de 12 | 19.2 s | -496.2 s | -0 % | 3.3 | 47.82 veh | -0.5 % | -0.7 veh | 67 |
| 150 % | prioridad | 0 de 12 | 55.8 s | -459.6 s | +0.2 % | 1.6 | 47.57 veh | -1 % | -0.9 veh | 67.4 |
| 150 % | ruteo | 0 de 12 | 62.9 s | -452.5 s | -0 % | 3.5 | 47.84 veh | -0.5 % | -0.5 veh | 67.2 |

Emergencias que no llegaron en 3600 s: 0.

Trayectos (ruta base, % del largo sobre Av. Irarrázaval): Irarrázaval O→P 100.0 %, Irarrázaval P→O 100.0 %, aleatorio 1 22.4 %, aleatorio 2 21.6 %.

Las entradas forzadas son del anti-bloqueo (PR #11) y son una limitación del modelo.
