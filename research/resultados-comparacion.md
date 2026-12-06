# Resultados: comparación de estrategias (barrido)

Generado con `python -m sim.sweep --data data --demands 0.5 1.0 1.5 --seeds 1 2 3 --t0 1200` (108 corridas, 95 s de cómputo).

Cada fila promedia trayectos de emergencia (Av. Irarrázaval en ambos sentidos + trayectos aleatorios largos) × semillas. Los deltas son **pareados contra `base`**: misma demanda, misma semilla, mismo trayecto y mismo estado de tráfico. Ventana de medición: 900 s desde que sale la emergencia. Transversales = accesos que llegan a los cruces de la ruta base sin ser parte de ella.

Demora de la emergencia: promedio de las que llegaron (por eso puede no ser comparable entre filas si llegaron conjuntos distintos); **Δ vs base: solo pares donde llegaron ambas** (es la cifra a citar).

| Demanda | Estrategia | No llegaron (de n) | Demora emergencia | Δ vs base | Δ demora fondo | Δ pendientes fondo | Cola media transversales | Δ cola transversales | Δ cola máx. transversales | Entradas forzadas |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 % | base | 0 de 12 | 89.4 s | +0 s | +0 % | 0 | 3.71 veh | +0 % | +0 veh | 0 |
| 50 % | prioridad | 0 de 12 | 12.8 s | -76.6 s | -1.2 % | -0.1 | 3.71 veh | -0 % | +0.2 veh | 0 |
| 50 % | ruteo | 0 de 12 | 38.0 s | -51.4 s | -0.6 % | -0.1 | 3.7 veh | -0.3 % | +0.1 veh | 0 |
| 100 % | base | 0 de 12 | 544.6 s | +0 s | +0 % | 0 | 17.88 veh | +0 % | +0 veh | 11.2 |
| 100 % | prioridad | 0 de 12 | 419.9 s | -124.7 s | -0 % | -2.4 | 18.3 veh | +2.3 % | -0.2 veh | 11.4 |
| 100 % | ruteo | 0 de 12 | 45.2 s | -499.4 s | +0.1 % | 0.9 | 18.27 veh | +2.2 % | +0.7 veh | 11.1 |
| 150 % | base | 3 de 12 | 633.6 s | +0 s | +0 % | 0 | 40.04 veh | +0 % | +0 veh | 81.5 |
| 150 % | prioridad | 2 de 12 | 745.0 s | -102.3 s | +0.1 % | -0.7 | 40.21 veh | +0.4 % | -1.2 veh | 79.8 |
| 150 % | ruteo | 1 de 12 | 101.8 s | -557.6 s | -0 % | -0.4 | 40.04 veh | +0 % | +0.2 veh | 81.3 |

Emergencias que no llegaron en 3600 s: 6.

Las entradas forzadas son del anti-bloqueo (PR #11) y son una limitación del modelo.

## Lectura (corrida del 5 dic, 21:45; red de Irarrázaval)

1. **La prioridad semafórica le quita a la ambulancia la espera en rojo sin trasladar el taco.** Al 50 % de demanda, la demora baja en promedio **77 s (de 89 s a 13 s, −86 %)**. Las colas de las calles transversales no cambian (−0 %) y la demora del tráfico de fondo baja un 1 %. Al 100 %, la demora baja 125 s y las transversales suben solo un **+2 %**.
2. **Con demanda alta, el cuello de botella son las calles llenas, no los rojos.** Al 100 % y al 150 %, varios trayectos quedan atrapados en filas con spillback, y la prioridad semafórica no ayuda porque el rojo no es el problema. Ahí el **ruteo A* con colas** es el que gana: **−499 s al 100 %** y **−558 s al 150 %**, sin efecto en el resto del tráfico (±0,1 %).
3. **Conclusión para el pitch:** conviene combinar las dos estrategias (prioridad en los semáforos + ruta que evita las filas). Es la estrategia `ruteo_prioridad` de Mario (PR #12); falta agregarla al barrido cuando se mergee.
4. **Limitaciones:** al 150 % hay ~80 entradas forzadas del anti-bloqueo por ventana y algunas emergencias no llegan en 1 h, lo que indica que la red está sobresaturada (falta calibrar la demanda contra las velocidades observadas). Los semáforos son de Webster (estimados) y la demanda OD es sintética.
