# Resultados: comparación de estrategias (barrido)

Generado con `python -m sim.sweep --data data --demands 0.5 1.0 1.5 --seeds 1 2 3 --t0 1200` (144 corridas, 37 s de cómputo).

Cada fila promedia trayectos de emergencia (Av. Irarrázaval en ambos sentidos + trayectos aleatorios largos) × semillas. Los deltas son **pareados contra `base`**: misma demanda, misma semilla, mismo trayecto y mismo estado de tráfico. Ventana de medición: 900 s desde que sale la emergencia. Transversales = accesos que llegan a los cruces de la ruta base sin ser parte de ella.

**Cómo se calcula cada columna:**
- *Demora emergencia*: promedio de las que llegaron (puede no ser comparable entre filas si llegaron conjuntos distintos).
- *Δ vs base* (emergencia): **media de las diferencias pareadas**, solo en los pares donde llegaron ambas; las corridas en que alguna no llegó quedan fuera y se cuentan en *No llegaron*. Es la cifra a citar.
- *Δ demora fondo* y *Δ cola transversales* (%): **cociente de sumas** (Σ estrategia / Σ base − 1) sobre todas las corridas del grupo.
- *Δ pendientes fondo* y *Δ cola máx. transversales*: media de las diferencias pareadas.

| Demanda | Estrategia | No llegaron (de n) | Demora emergencia | Δ vs base | Δ demora fondo | Δ pendientes fondo | Cola media transversales | Δ cola transversales | Δ cola máx. transversales | Entradas forzadas |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 % | base | 0 de 12 | 60.5 s | +0 s | +0 % | 0 | 2.64 veh | +0 % | +0 veh | 0 |
| 50 % | prioridad | 0 de 12 | 18.8 s | -41.7 s | -0.2 % | 0 | 2.7 veh | +2.1 % | +0 veh | 0 |
| 50 % | ruteo | 0 de 12 | 42.1 s | -18.4 s | -0 % | 0 | 2.64 veh | +0.1 % | +0 veh | 0 |
| 50 % | ruteo_prioridad | 0 de 12 | 12.4 s | -48.1 s | -0.1 % | 0 | 2.67 veh | +1.1 % | +0 veh | 0 |
| 100 % | base | 0 de 12 | 96.8 s | +0 s | +0 % | 0 | 21.57 veh | +0 % | +0 veh | 3.7 |
| 100 % | prioridad | 0 de 12 | 48.1 s | -48.7 s | +0.7 % | 11.4 | 22.25 veh | +3.2 % | +1.7 veh | 4.1 |
| 100 % | ruteo | 0 de 12 | 46.3 s | -50.5 s | -0.5 % | -0.7 | 21.6 veh | +0.1 % | +0 veh | 3.3 |
| 100 % | ruteo_prioridad | 0 de 12 | 24.2 s | -72.6 s | -0.3 % | -0.3 | 21.6 veh | +0.2 % | -0.2 veh | 3.4 |
| 150 % | base | 0 de 12 | 515.4 s | +0 s | +0 % | 0 | 48.07 veh | +0 % | +0 veh | 66.6 |
| 150 % | prioridad | 0 de 12 | 433.6 s | -81.8 s | +3 % | 46.3 | 50.02 veh | +4.1 % | +3.7 veh | 79.2 |
| 150 % | ruteo | 0 de 12 | 62.9 s | -452.5 s | -0 % | 3.5 | 47.84 veh | -0.5 % | -0.5 veh | 67.2 |
| 150 % | ruteo_prioridad | 0 de 12 | 31.7 s | -483.7 s | +0.1 % | 2.8 | 47.77 veh | -0.6 % | -0.7 veh | 68 |

Emergencias que no llegaron en 3600 s: 0.

Trayectos (ruta base, % del largo sobre Av. Irarrázaval): Irarrázaval O→P 100.0 %, Irarrázaval P→O 100.0 %, aleatorio 1 22.4 %, aleatorio 2 21.6 %.

Las entradas forzadas son del anti-bloqueo (PR #11) y son una limitación del modelo.

## Solo Av. Irarrázaval (trayectos O→P y P→O, 100 % sobre la avenida; 6 corridas por fila, todas llegaron)

| Demanda (datos calibrados) | Base | Prioridad | Ruteo | **Ruteo + prioridad** |
|---|---|---|---|---|
| 50 % (valle) | 55 s de demora (158 s de viaje) | 16 s (−39 s) | 45 s (−10 s) | **13 s (−42 s)** |
| **100 % (punta real)** | **56 s (159 s)** | 19 s (−37 s) | 24 s (−32 s) | **6 s (−50 s)** |
| 150 % (saturación) | 239 s (342 s) | 194 s (−45 s) | 63 s (−176 s) | **41 s (−198 s)** |

## Lectura (6 dic, 00:50; demanda calibrada: 100 % = punta real)

1. **En la hora punta real, la ambulancia pierde casi 1 minuto por congestión en 1,4 km de Irarrázaval** (56 s de demora). Con **ruteo + prioridad baja a 6 s (−89 %)**. En todos los trayectos del barrido, la demora media pasa de 97 s a 24 s.
2. **No traslada el taco:** con `ruteo_prioridad`, las colas de las transversales cambian +0,2 % al 100 % y −0,6 % al 150 %, y la demora del tráfico de fondo, menos de ±0,5 %. La **prioridad sola** sí tiene un costo pequeño (transversales +3–4 %, unos 11 viajes de fondo más pendientes al 100 %).
3. **Con saturación (150 %) el problema son las filas:** la prioridad sola apenas ayuda (−45 s), mientras que la ruta con colas sí (−176 s). La combinación lleva la demora de 239 s a 41 s.
4. **Mensaje para el pitch:** "En hora punta, la combinación de prioridad semafórica + ruta inteligente le devuelve a la ambulancia ~50 s en 1,4 km sin empeorar las calles transversales. En un paro cardíaco, cada minuto es 7–10 % de supervivencia (`research/problema.md`)".
5. **Limitaciones:** la calibración es por velocidad media (sin aforos de Irarrázaval) y los semáforos son de Webster (estimados). Al 150 % hay ~70–80 entradas forzadas del anti-bloqueo por ventana.

