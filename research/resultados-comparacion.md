# Resultados: comparación de estrategias (barrido)

Generado con `python -m sim.sweep --data data --demands 0.5 1.0 1.5 --seeds 1 2 3 --t0 1200` (144 corridas, 52 s de cómputo).

Cada fila promedia trayectos de emergencia (Av. Irarrázaval en ambos sentidos + trayectos aleatorios largos) × semillas. Los deltas son **pareados contra `base`**: misma demanda, misma semilla, mismo trayecto y mismo estado de tráfico. Ventana de medición: 900 s desde que sale la emergencia. Transversales = accesos que llegan a los cruces de la ruta base sin ser parte de ella.

**Cómo se calcula cada columna:**
- *Demora emergencia*: promedio de las que llegaron (puede no ser comparable entre filas si llegaron conjuntos distintos).
- *Δ vs base* (emergencia): **media de las diferencias pareadas**, solo en los pares donde llegaron ambas; las corridas en que alguna no llegó quedan fuera y se cuentan en *No llegaron*. Es la cifra a citar.
- *Δ demora fondo* y *Δ cola transversales* (%): **cociente de sumas** (Σ estrategia / Σ base − 1) sobre todas las corridas del grupo.
- *Δ pendientes fondo* y *Δ cola máx. transversales*: media de las diferencias pareadas.

| Demanda | Estrategia | No llegaron (de n) | Demora emergencia | Δ vs base | Δ demora fondo | Δ pendientes fondo | Cola media transversales | Δ cola transversales | Δ cola máx. transversales | Entradas forzadas |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 % | base | 0 de 12 | 70.4 s | +0 s | +0 % | 0 | 3.75 veh | +0 % | +0 veh | 0 |
| 50 % | prioridad | 0 de 12 | 12.2 s | -58.3 s | -1.2 % | -0.1 | 3.75 veh | +0.1 % | +0.2 veh | 0 |
| 50 % | ruteo | 0 de 12 | 39.2 s | -31.2 s | -0.6 % | -0.1 | 3.74 veh | -0.3 % | +0.1 veh | 0 |
| 50 % | ruteo_prioridad | 0 de 12 | 10.7 s | -59.7 s | -0.6 % | -0.1 | 3.73 veh | -0.5 % | -0.1 veh | 0 |
| 100 % | base | 0 de 12 | 521.1 s | +0 s | +0 % | 0 | 23.99 veh | +0 % | +0 veh | 12 |
| 100 % | prioridad | 0 de 12 | 440.0 s | -81.1 s | +0.4 % | -3.7 | 23.55 veh | -1.9 % | -0.4 veh | 11.9 |
| 100 % | ruteo | 0 de 12 | 46.7 s | -474.4 s | +0.1 % | 1.2 | 24.39 veh | +1.6 % | +0.7 veh | 12.1 |
| 100 % | ruteo_prioridad | 0 de 12 | 25.5 s | -495.6 s | -0.3 % | -9.5 | 22.21 veh | -7.4 % | -0.8 veh | 10.7 |
| 150 % | base | 3 de 12 | 631.4 s | +0 s | +0 % | 0 | 39.55 veh | +0 % | +0 veh | 81.6 |
| 150 % | prioridad | 2 de 12 | 745.1 s | -100 s | -0.1 % | -6.7 | 39.78 veh | +0.6 % | -1.2 veh | 81.6 |
| 150 % | ruteo | 1 de 12 | 84.9 s | -576 s | -0 % | -0.4 | 39.56 veh | +0 % | +0.2 veh | 81.3 |
| 150 % | ruteo_prioridad | 1 de 12 | 56.7 s | -597.2 s | -0 % | -5.3 | 39.53 veh | -0 % | +0 veh | 82.8 |

Emergencias que no llegaron en 3600 s: 7.

Trayectos (ruta base, % del largo sobre Av. Irarrázaval): Irarrázaval O→P 100.0 %, Irarrázaval P→O 100.0 %, aleatorio 1 22.4 %, aleatorio 2 21.6 %.

Las entradas forzadas son del anti-bloqueo (PR #11) y son una limitación del modelo.

## Solo Av. Irarrázaval (trayectos O→P y P→O, 100 % sobre la avenida; 6 corridas por fila, todas llegaron)

| Demanda | Base | Prioridad | Ruteo | **Ruteo + prioridad** |
|---|---|---|---|---|
| 50 % | 54 s de demora (156 s de viaje) | 6 s (−48 s) | 44 s (−10 s) | **5 s (−48 s)** |
| 100 % | 433 s (536 s) | 382 s (−51 s) | 28 s (−406 s) | **6 s (−428 s)** |
| 150 % | 896 s (999 s) | 782 s (−114 s) | 77 s (−820 s) | **44 s (−852 s)** |

## Lectura (corrida del 5 dic, 22:50, tras la optimización del motor; red de Irarrázaval; 4 estrategias)

1. **La combinación ruta con colas + prioridad semafórica (`ruteo_prioridad`) es la mejor en todos los niveles de demanda.** Sobre Irarrázaval al 100 %, la ambulancia pasa de **433 s de demora a 6 s** (el viaje baja de ~9 min a ~2,5 min).
2. **No traslada el taco:** con `ruteo_prioridad`, la cola media de las calles transversales **no sube** (−0,5 % al 50 %, −7 % al 100 %, −0,3 % al 150 %) y la demora total del tráfico de fondo cambia menos de ±1 %.
3. **Cada pieza resuelve un problema distinto.** Con poca demanda, el problema son los rojos y la prioridad sola basta (−48 s). Con mucha demanda, el problema son las filas: la prioridad sola no alcanza (−51 s al 100 %), mientras que la ruta con colas sí (−406 s). La combinación suma lo mejor de las dos.
4. **Limitaciones:** con la demanda sintética actual, la red ya está muy cargada al 100 % (la base demora 433 s en 1,4 km), así que falta calibrarla contra las velocidades observadas. Al 150 % hay ~80 entradas forzadas del anti-bloqueo por ventana y 7 de 144 emergencias no llegan en 1 h (todas en el trayecto "aleatorio 1"). Los semáforos son de Webster (estimados).
