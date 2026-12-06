# 0026: La emergencia con la prioridad pasa al frente de la fila de su acceso

- **Fecha / hora:** dom 6 dic
- **Estado:** Propuesta
- **Quién decide:** Mario

## Contexto
Una emergencia con el verde forzado a su favor podía quedar detenida en el cruce: el motor era FIFO en la fila, así que
esperaba a que saliera cada auto que llegó antes. Medido en la red real (14 viajes aleatorios, estrategia `anticipada_ruteo`):
117,6 s detenida **con su verde concedido**, el 100 % por autos delante (0 s por falta de espacio aguas abajo, pares, cedas
o intervalo entre autos). Casos de 9, 16, 20 y 72 s. En pantalla se ve como la ambulancia en verde que igual se detiene.

## Opciones consideradas
1. **Dejar FIFO** (decisión 0005): simple, pero el verde forzado no sirve cuando la fila es larga.
2. **Pasar al frente de la fila al recibir la prioridad:** los autos "se abren", como en la realidad. Riesgo: los autos
   adelantados pierden el verde forzado apenas cruza la emergencia (medido en una prueba: +33 s a un auto, un ciclo completo).
3. **Opción 2 + traspaso del verde** a los autos adelantados hasta que salgan.

## Decisión
Opción 3 (`EMERGENCY_OVERTAKES_QUEUE`, `Simulation._promote` y `_hand_over_green`):
- Al recibir la prioridad de su acceso (o llegar con ella ya concedida), la emergencia pasa al frente de la fila, **detrás de
  las emergencias que ya iban adelante** (una emergencia no adelanta a otra, decisión 0022).
- Al cruzar, si quedan en la fila autos que adelantó, el verde forzado pasa a nombre del último de ellos y se suelta cuando
  cruza, o a los `YIELD_HOLD_MAX_S` = 30 s (SUPUESTO, por si quedan bloqueados). Así salen igual que antes.
- Apagar la constante reproduce el comportamiento anterior (experimentos de `research/`).

## Resultados
Barrido `python -m sim.sweep --demands 1.0 --seeds 1-6` (red real, 24 corridas por estrategia, mismo estado de tráfico):

| | `anticipada_ruteo` sin cambio | con cambio |
|---|---|---|
| Demora de la emergencia | 21,1 s | **6,7 s** |
| Δ vs base estática | −63,8 s | −78,2 s |
| Δ demora de fondo | +0,3 % | +0,3 % |
| Δ cola de transversales | +4,2 % | +4,4 % |
| Esperas con verde concedido (14 viajes) | 117,6 s | 0 s |

`ruteo` (sin prioridad) no cambia: 52,0 s en ambos.

## Consecuencias
- Las cifras de la ficha con `anticipada_ruteo` mejoran; hay que regenerarlas con este motor (decisión 0025 para la referencia).
- Aplica a toda estrategia con prioridad semafórica, no solo a la anticipada.
- Limitación: la fila se reordena al instante; el dibujo (`SmoothFrames`) puede mostrar un salto de la ambulancia al frente.
- Pruebas: `tests/test_adelanta_fila.py`; se actualizó `test_prioridad.py::test_fila_delante_de_la_emergencia_tambien_avanza`
  (ya no exige que la fila salga antes de la emergencia).
