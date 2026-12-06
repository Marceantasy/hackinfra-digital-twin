# 0023: La mejor regla y el agente en la API y el frontend

- **Fecha / hora:** dom 6 dic, ~05:30
- **Estado:** Aceptada
- **Quién decide:** Mario (falta avisar a Marcelo y Conso)

## Contexto
La 0017 dejó el agente como experimento "sin tocar API ni frontend", y la regla `anticipada_ruteo` solo existía en el
banco de pruebas (`sim/agent_compare.py`). La demo, por lo tanto, no mostraba la mejor política medida
(`research/informe-agente-vs-deterministas.md`: `anticipada_ruteo` gana a `ruteo_prioridad` en 6 casos y pierde en 0).

## Opciones
1. Dejarlo en el banco de pruebas.
2. Exponer `anticipada_ruteo` y `agente_ruteo` en `POST /trip`, en la simulación en vivo y en el selector.

## Decisión
Opción 2. Enmienda a la 0017 (sale del experimento) y a la 0006. **Cambio no aditivo:** el enum `strategy` de `POST /trip`
queda en `base` (la referencia de la comparación), `anticipada_ruteo` y `agente_ruteo`; **salen de la API** `prioridad`,
`ruteo`, `ruteo_prioridad`, `prioridad_vaciado`, `vaciado_adaptativo` y `ola_verde` (ahora responden 422). La respuesta puede
traer `controller`. El motor conserva las demás para reproducir los experimentos (`research/`), pero no se ofrecen en la
demo. Quien use `strategy` en la API debe cambiarlo (p. ej. F2 de `docs/handoff-funcionalidades.md` pide `ruteo_prioridad`: pasa
a `anticipada_ruteo`). El agente **empata** con la regla, no la supera: la interfaz lo dice.
- El controlador corre en la copia medida y en vivo sobre la misma grilla de 5 s anclada a la inyección: lo medido es lo que se ve.
- Sin `VELUM_API_KEY` o ante un error, el agente sigue la regla. **En vivo solo repite decisiones en caché** (la medición
  las deja ahí); una llamada de red en el bucle en vivo bloquearía el servidor.

## Consecuencias
Un `/trip` con `agente_ruteo` y caché vacía tarda (una llamada cada 10 s simulados): precalentar la caché antes de la demo.
El respaldo sin API estima ambas estrategias como `ruteo_prioridad`.
