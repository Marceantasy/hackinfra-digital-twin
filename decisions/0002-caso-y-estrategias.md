# 0002: Caso de estudio y estrategias a comparar

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** Marcelo, Consu, Mario

## Contexto
El track pide modelar un cruce, un corredor o un acceso y comparar el escenario actual con una propuesta **con la misma demanda**, midiendo demora, filas y viajes, sin trasladar el taco a otra calle. Nuestra propuesta es `sandbox_simulador_trafico.md`, que nace de un plan previo de emergencias.

## Decisión
- **Caso:** un sector urbano de Santiago con la red real de OSM. El área exacta sale de la comparación de datos de OSM (decisión 0007).
- **Vehículos especiales:** **ambulancias y carros de bomberos**. Los bomberos son más largos y ocupan más espacio en la cola.
- **Producto:** un sandbox donde se ajusta el flujo de autos, se lanza una emergencia entre un origen y un destino, y se mide su demora `T_real − T_libre`.
- **Estrategias**, sobre copias del **mismo estado de tráfico** y con la misma semilla, en orden de prioridad (si falta tiempo se cortan desde el final):
  1. **Base sin prioridad:** semáforos con tiempos de Webster. Es el escenario actual.
  2. **Prioridad semafórica:** verde anticipado en los cruces de la ruta.
  3. **Ruteo inteligente:** A* con colas en tiempo real vs. la ruta más corta estática.
  4. **Ola verde** coordinada en el corredor.
- **Para responder si el taco se traslada:** además de la demora de la emergencia, se mide la demora total del tráfico de fondo, los viajes completados y pendientes, y la ocupación de las calles transversales en cada estrategia.

## Consecuencias
- El simulador debe soportar copia del estado y semillas fijas (ver 0003).
- Las métricas del contrato (0006) incluyen tanto la emergencia como el tráfico de fondo.
- El pitch se cuenta desde el impacto: cada minuto de demora de una ambulancia o un carro de bomberos importa.
