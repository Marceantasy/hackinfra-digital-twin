# 0029: La propuesta pasa de `anticipada_ruteo` a `vaciado_adaptativo`

- **Fecha / hora:** 6 dic 2026
- **Estado:** Aceptada
- **Quién decide:** Mario (a pedido, tras medir)

## Contexto
La 0028 hizo `base_rojo` la referencia (GPS con tráfico que cruza en rojo). Al compararla por la misma ruta A*, la `anticipada_ruteo`
(0023) dejó de ganar en saturación: +27,8 s peor, 10 de 36 viajes peor. La prioridad sola también falla ahí (+7,2 s). Dar verde en la
ruta no ayuda si las calles de salida están llenas.

## Opciones consideradas
1. **Mantener `anticipada_ruteo`:** gana 12–15 s a demanda normal, pierde en saturación.
2. **Calibrar su A* (sin espera de semáforo, margen 30 %):** mejora, pero cambia la ruta y no es comparable con el baseline (`research/calibrar-astar.csv`).
3. **`vaciado_adaptativo` (0020):** ruta más corta + verde forzado a tiempo.

## Decisión
La propuesta es `vaciado_adaptativo`. Contra `base_rojo`, tiempo total, 36 viajes por demanda (9 semillas): −28,2 / −40,6 / −28,8 s
(50 / 100 / 150 %), peor en 0 / 0 / 4 viajes; contra `base`, −56,4 / −84,4 / −491,4 s. El fondo no empeora (−0,4 % a −1,3 % de demora; −9,8 viajes pendientes en saturación).

## Consecuencias
- Enmienda de la 0023 (mejor método) y del contrato 0006: `POST /trip` acepta `vaciado_adaptativo`, que es el default de la API, del front y del turno SAMU. `anticipada_ruteo` y `agente_ruteo` siguen disponibles.
- Se eligió después de probar seis estrategias; el margen de 9 s viene de las semillas 1–4. La ruta es la estática y la referencia usa A*: no van por el mismo camino.
- En el front, «ambulancia atrapada» con la semilla 42 sale 49 s peor (187 s contra 138 s), y con las semillas 1–3 gana. Está documentado en `docs/cifras.md`.
- `agente_ruteo` es la `anticipada` con IA: no se ofrece como mejora. Los tests de `anticipada_ruteo` siguen vigentes porque prueban el mecanismo del motor.
- Cifras: `docs/cifras.md`, `docs/pitch-anticipada.html`, `research/cifras-ficha*`.
