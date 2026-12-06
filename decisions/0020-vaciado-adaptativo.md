# 0020: Vaciado adaptativo (estrategia `vaciado_adaptativo`)

- **Fecha / hora:** dom 6 dic, ~02:00
- **Estado:** Aceptada
- **Quién decide:** Mario

## Contexto
El vaciado fijo de la 0018 (k=5 cruces, alargue `w=0,6`) deja en punta calibrada una demora de la ambulancia de
~13-22 s con `prioridad`, de la que recupera solo ~4-11 s. Alarga siempre lo mismo, llegue como llegue la
ambulancia y sea corta o larga la fila, y no cubre el caso en que la ambulancia llega en rojo. Además la
`prioridad` actual fuerza el verde y deja en rojo a las transversales desde que la ambulancia entra al arco, aunque falten
50 s para el cruce.

## Opciones consideradas
1. **Seguir con el vaciado fijo (0018):** simple, ya medido; deja la mayor parte de la demora y no ayuda cuando llega en rojo.
2. **Tres mejoras sueltas** (alargue proporcional a la fila, adelantar el verde, k adaptativo): se solapan entre sí.
3. **Un solo mecanismo: verde forzado anticipado.** Para cada semáforo de la ruta, `t_set = ETA − fila × headway −
   margen − despeje`; recién ahí se fuerza el verde del acceso. Hace las tres cosas a la vez.

## Decisión
Opción 3, estrategia `vaciado_adaptativo` (ruta estática + este verde forzado), margen 9 s:
- **Alargue proporcional a la fila:** el verde forzado empieza `fila × headway` antes de la llegada.
- **Adelantar el verde:** si la ambulancia llega en rojo, el verde se adelanta recortando la fase en curso, que conserva al menos `MIN_GREEN_S` = 7 s.
- **k adaptativo:** no hay k; cada semáforo se agenda por su ETA (a velocidad libre, cota inferior) y se revisa al llegar la hora.
- Si el verde natural ya cubre la llegada, no se corta a nadie.
- Salvaguarda: un verde forzado que no logra pasar a la ambulancia (spillback) se suelta a los 60 s y se reintenta a los 30 s.

## Resultados (research/adaptativo.md)
Margen elegido con semillas 1-4; evaluado con 5-12 (otras). Frente a `prioridad`, mismo tráfico:
- Punta calibrada (×0,55): demora 12,6 s → ~1 s (mediana −6,6 s), 78 % de los viajes mejora, 0 % empeora, red −0,3 %.
- Demanda ×1,25 y ×1,5: mediana −35 s y −130 s, red −4,7 % y −5,1 %.
- Bloqueo total (`avenida`, `entradas`, ~2× la punta real): el costo para la red es −0,5 %, pero entre 16 y 25 % de los viajes queda peor que `prioridad` y una ambulancia de 32 no llega en `entradas`. Ahí ninguna estrategia sirve (demoras de 700-800 s).

## Consecuencias
- Valor nuevo y aditivo en `strategy` de `POST /trip`; el contrato (0006) no cambia.
- El ETA usa velocidad libre y la fila al momento de revisar: no anticipa autos que se sumen después.
- El mapa en vivo sigue mostrando la fase normal durante el verde forzado (pendiente de `sim/frames.py`).
- Margen, `ADAPT_MAX_S` y `ADAPT_COOLDOWN_S` son SUPUESTOS ajustados con la demanda sintética calibrada.
- Reproducir: `python -m sim.adapt_sweep --seeds 5 6 7 8 9 10 11 12 --scenarios calibrado general125 general150 avenida entradas --margins 9 --csv ...`

## Actualización E1 (dom 6 dic, ~04:30): margen creciente y recálculo en cada tramo
Dos cambios al `vaciado_adaptativo` (Fase 4b, E1; ver también 0022):
- **Margen = `adapt` + `ADAPT_UNCERT` × (tiempo que falta)**, con `ADAPT_UNCERT` = 0,05 (SUPUESTO). Los cruces lejanos tienen una ETA más incierta, así que se pide con más holgura; los cercanos conservan los 9 s.
- **Recálculo del `t_set`** al entrar a cada cuadra y al llegar a la línea (`ADAPT_REARM`). Antes solo se reprogramaba si la emergencia iba más lenta. Los eventos llevan una generación (`Vehicle.adapt_gen`) para no acumular duplicados.

Medición (`research/jit-margen/*.csv`; `python -m sim.adapt_sweep --margins M --uncert U [--no-rearm]`; trips 0-3, `calibrado` y `general125`, 16 viajes por celda):

| Variante | calibrado media (s) | general125 media (s) | general125 red vs `prioridad` |
|---|---|---|---|
| A: 9 fijo, sin recálculo (antes), semillas 5-8 | 1,1 | 54,3 | −20 210 s |
| D: 9 fijo + recálculo | 1,1 | 53,5 | −20 262 s |
| **E: 9 + 0,05·falta + recálculo (elegida)** | 1,1 | 51,2 | −20 064 s |
| F: 6 + 0,05·falta | 1,3 | 54,1 | −20 074 s |
| B: 3 + 0,10·falta | 1,3 | **84,1** | −13 730 s |
| C: 0 + 0,15·falta | 3,6 | 80,4 | −23 545 s |

Con otras semillas (9-12, no usadas para elegir): A 17,7 s → E 14,7 s en `general125` (red −13 525 → −12 159 s); en `calibrado` igual (0,9 s).

Hallazgos:
- **No bajar la base del margen.** Con 3 s o 0 s de base, los cruces cercanos quedan sin holgura y en congestión la ambulancia llega más tarde que la ETA (cota inferior): 54 → 84 s de demora media.
- **Con ETA exacta (la del motor) la ganancia es pequeña** (dentro del ruido de 16 viajes). Donde sí se nota es con error de ETA proporcional a la distancia (corredor sintético, `tests/test_jit_margen.py`): con +25 % de error el recálculo baja la demora de 8,1 s a 2,9 s y el margen creciente a 0,3 s.
- Costo: algo más de verde forzado en cruces lejanos (la red gana ~10 % menos en la 2.ª tanda de semillas).

## Actualización E2 (dom 6 dic, ~05:30): una ETA realista para decidir cuándo forzar el verde empeora el resultado
**Problema medido.** La ETA que usa el verde anticipado es de velocidad libre y se equivoca mucho en congestión. Tiempo real de cruce contra ETA al nacer la ambulancia (`research/eta-congestion/medir_error_eta.py`): `general125` ×1,3–1,45 en cruces lejanos, `general150` ×1,4–1,9, `avenida` y `entradas` (bloqueo) ×5–15.

**Prueba.** ETA con congestión (`_adapt_eta(..., mode)`): el tiempo de cada arco intermedio pasa a ser "los autos que ya están en el arco salen a una tasa y la emergencia después del último". Tasa de saturación (`sat`) o tasa de salida medida por arco (`med`, `Edge.svc_s`: promedio móvil del tiempo entre salidas con fila). Se redujo el sesgo de la ETA a la mitad (`general150`: +0,22 → +0,10; `avenida`: +0,47 → +0,24), pero hay sobreestimaciones de hasta ×3.

**Resultado en el barrido** (semillas 5-12, 4 viajes por semilla, 32 por escenario; demora media de la ambulancia en s; "no llegó" = 3600 s):

| ETA para el momento de forzar / para sostener | calibrado | general125 | general150 | avenida | entradas |
|---|---|---|---|---|---|
| libre / libre (hoy) | 1,0 | **32,9** | **137** | 1062 | 630 |
| sat / libre | 1,0 | 75,6 | 344 | 1225 | 775 |
| sat / med | 1,0 | 102 | 293 | 1177 | 782 |
| med / med | 1,8 | 121 | 436 | 1225 | 809 |
| libre / med | 1,0 | 31,0 | 136 | 1139 | 621 |

**Conclusión.** Una ETA realista para decidir *cuándo* forzar el verde es peor en congestión (hasta ×3 de demora). Es circular: la tasa de salida medida incluye los rojos, o sea lo que pasa sin intervenir, y una ETA más lenta retrasa justo el verde que vacía la fila. Para vaciar un atasco el verde tiene que empezar **lo antes posible**, y la ETA de velocidad libre (cota inferior) es lo que hace eso. Por eso `ETA_SET_MODE` y `ETA_HOLD_MODE` quedan en `"libre"`. Usar la ETA realista solo para *sostener* el verde (`libre / med`) no aporta de forma clara (mediana mejor en `general150`, pero la red gana menos y en `avenida` no llegan 7 de 32 en lugar de 3).

La implementación de la prueba (tasa de salida medida en `Edge`, `_adapt_eta(..., mode)`, `--eta-set`/`--eta-hold`) se retiró del motor para no chocar con el avance reducido en atascos que se está implementando aparte; está en el commit `2ea5a3b` de la rama `mario/eta-congestion`. Lo que sigue (E2, paso 2): sostener el verde por progreso de la emergencia, no por tiempo.

## Actualización E2 paso 2: verde sostenido por progreso (sin ganancia clara, desactivado)
**Prueba.** En vez del techo fijo de 60 s, el verde forzado se revisa cada `ADAPT_CHECK_S`=10 s y se sostiene mientras la emergencia avance (cambia su puesto en la fila); se suelta si lleva `ADAPT_STALL_S` sin avanzar o llega al tope `ADAPT_CAP_S`=300 s (`ADAPT_PROGRESS`). Barrido de 8 semillas × 4 viajes por escenario (`research/verde-progreso/`), demora media / mediana de la ambulancia en s:

| | general125 | general150 | avenida | entradas |
|---|---|---|---|---|
| techo fijo 60 s (hoy) | 32,9 / 16,8 | 137 / 104 | 1062 / 631 (3 sin llegar) | 630 / 476 |
| progreso, estancado 30 s | 29,7 / 16,8 | 141 / 83 | 1120 / 550 (6) | 635 / 453 |
| progreso, estancado 15 s | 31,0 / 16,8 | 132 / 83 | 1117 / 559 (6) | 685 / 455 |
| progreso, estancado 60 s | 28,9 / 16,8 | 145 / 83 | 1112 / 509 (7) | 587 / 419 |
| progreso 30 s + cooldown 10 s | 28,9 / 16,8 | 115 / 83 | 1098 / 528 (7) | 655 / 438 |

`calibrado` queda idéntico (1,0 s). **Conclusión:** la mediana mejora algo en `general150`, `avenida` y `entradas`, pero la media queda plana y en `avenida` no llegan 6-7 viajes de 32 (3 con el techo fijo); además la red gana menos (`Δred` en `avenida`/`entradas` pasa de negativo a positivo con 60 s). Con tan pocas semillas la diferencia no es significativa, así que `ADAPT_PROGRESS = False` por defecto. El comportamiento actual no cambia. Queda disponible para reproducir (`--stall`, `--cooldown`, `--no-progress` en `sim/adapt_sweep.py`) y con tests (`tests/test_eta_tolerancia.py`).
