# 0002: Caso de estudio y estrategias a comparar

- **Fecha:** 2026-12-05
- **Estado:** Propuesta (las estrategias de la Fase 4 deben confirmarse)
- **Quién decide:** Marcelo, Consu, Mario

## Contexto
El track pide modelar un cruce, un corredor o un acceso y comparar el escenario actual con una propuesta **con la misma demanda**, midiendo demora, filas y viajes, sin trasladar el taco a otra calle. Nuestra propuesta es `sandbox_simulador_trafico.md`.

## Decisión
- **Caso:** un sector urbano de Santiago (aprox. un corredor con sus calles transversales) con la red real de OSM. El área exacta se define en la decisión 0007.
- **Producto:** un sandbox donde se ajusta el flujo de autos, se lanza un vehículo especial (por ejemplo, de emergencia) entre un origen y un destino, y se mide su demora `T_real − T_libre`.
- **Comparación (propuesta):** sobre copias del **mismo estado de tráfico**:
  1. **Base:** semáforos con tiempos de Webster, sin prioridad.
  2. **Prioridad semafórica:** verde anticipado en los cruces de la ruta del vehículo especial.
  3. *(Si alcanza el tiempo)* **Ola verde** coordinada en el corredor.
- **Para responder si el taco se traslada:** además de la demora del vehículo especial, se mide la demora total del tráfico de fondo y la ocupación de las calles transversales en cada estrategia.

## Consecuencias
- El simulador debe soportar copia del estado y semillas fijas (ver 0003).
- Las métricas del contrato (0006) incluyen tanto el vehículo especial como el tráfico de fondo.
