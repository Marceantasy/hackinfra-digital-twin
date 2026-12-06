# 0029: La propuesta pasa de `anticipada_ruteo` a `vaciado_adaptativo`

- **Fecha / hora:** 6 dic 2026
- **Estado:** Aceptada
- **Quién decide:** Mario (a pedido, tras medir)

## Contexto
La 0028 hizo `base_rojo` la referencia (GPS con tráfico que cruza en rojo). Al compararla por la misma ruta A*, la `anticipada_ruteo`
(0023) dejó de ganar en saturación: +27,8 s peor, 10 de 36 viajes peor. La prioridad sola también falla ahí (+7,2 s). Dar verde en la
ruta no ayuda si las calles de salida están llenas.

## Opciones consideradas
Seis estrategias probadas contra `base_rojo` (tiempo total, 36 viajes por demanda, `research/cifras-ficha.csv`):
1. **`anticipada_ruteo` (A* + verde anticipado):** −15 / −12 s a demanda baja y normal, **+27,8 s en saturación** (10 de 36 peor).
2. **`prioridad` (ruta estática + prioridad):** −23 / −28 s, +7,2 s en saturación (8 peor).
3. **`adaptativo_ruteo` (A* + verde adaptativo, misma ruta que la referencia):** −20 / −14 s, **+23,1 s en saturación** (7 peor).
4. **`anticipada_ruteo` con el A* calibrado (sin espera de semáforo, margen 30 %):** mejora, pero cambia la ruta respecto del baseline (`research/calibrar-astar.csv`).
5. **`ruteo_prioridad` (A* + prioridad):** igual de débil en saturación (+27,8 s).
6. **`vaciado_adaptativo` (0020):** ruta más corta + verde forzado a tiempo: gana en las tres demandas.

## Decisión
La propuesta es `vaciado_adaptativo`. Contra `base_rojo`, tiempo total, 36 viajes por demanda (9 semillas): −28,5 / −25,2 / −29,3 s
(50 / 100 / 150 %), peor en 0 / 0 / 3 viajes; contra `base`, −56,4 / −84,4 / −491,4 s. El fondo no empeora (−0,2 % a −1,4 % de demora; −5,7 viajes pendientes en saturación).

## Consecuencias
- Enmienda de la 0023 (mejor método) y del contrato 0006: `POST /trip` acepta `vaciado_adaptativo`, que es el default de la API, del front y del turno SAMU. `anticipada_ruteo` y `agente_ruteo` siguen disponibles.
- Se eligió después de probar seis estrategias; el margen de 9 s viene de las semillas 1–4. La ruta es la estática y la referencia principal usa A*: no van por el mismo camino. Por la misma ruta corta en ambos (`research/misma-ruta-estatica.csv`) el verde solo ahorra −34,9 / −36,8 / −54,6 s, sin viajes peores. Con el A* también en la propuesta pierde en saturación (+23,1 s). Sensibilidad a la pausa de 4 / 8 / 15 s: gana siempre (−20,9 a −34,8 s).
- En el front, «ambulancia atrapada» con la semilla 42 sale 49 s peor (187 s contra 138 s), y con las semillas 1–3 gana. Está documentado en `docs/cifras.md`.
- `agente_ruteo` es la `anticipada` con IA: no se ofrece como mejora. Los tests de `anticipada_ruteo` siguen vigentes porque prueban el mecanismo del motor.
- Cifras: `docs/cifras.md`, `docs/pitch-anticipada.html`, `research/cifras-ficha*`.
- **La referencia `base_rojo` pasa a ser el GPS más fuerte que probamos:** el A* sin cobrar la espera de semáforo (`REFERENCE_SIGNAL_WAIT = 0.0` en `sim/emergency.py`), porque su ambulancia cruza en rojo tras una pausa corta. Se probaron cinco calibraciones (`research/referencia-calibrada-*.csv`); esta es la más rápida a demanda normal (156 s en punta contra 172 s con la espera completa) y, por lo tanto, la más exigente: baja el ahorro de la propuesta de −40,6 a −25,2 s en punta. El front local (`offlineTrip.js`) usa el mismo costo.
