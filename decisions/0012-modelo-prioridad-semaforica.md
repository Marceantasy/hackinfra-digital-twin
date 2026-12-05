# 0012: Modelo de prioridad semafórica

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** Marcelo (implementación en `sim/engine.py`)

## Contexto
La estrategia `prioridad` (decisión 0002) es la propuesta principal del pitch. Hay que definir cómo se comporta un semáforo cuando se acerca una emergencia.

## Decisión
- **Detección:** cuando la emergencia **entra al arco** que llega a un semáforo, se activa la prioridad en ese cruce. Esto representa un emisor en el vehículo y un receptor en el cruce, con un alcance equivalente al largo de la cuadra.
- **Verde:** si su movimiento ya está en verde, se mantiene. Si está en rojo, recibe verde después de **4 s de despeje** (amarillo + todo rojo).
- **Todo el acceso** de la emergencia tiene verde, así que **la fila que está delante también avanza**. Sin eso, la emergencia quedaría atrapada detrás de los autos, porque el modelo es FIFO y no adelanta.
- **Los demás accesos** quedan en rojo mientras dure la prioridad.
- **Liberación:** cuando la emergencia cruza, el semáforo **vuelve a su ciclo normal** en la fase que le corresponde según el reloj, sin compensar a la transversal.
- La ruta es la misma que en `base`, para aislar el efecto del semáforo.
- Si dos emergencias piden el mismo cruce, se atiende a la primera.

## Consecuencias
- El costo para el resto del tráfico se ve en `background` (ventana fija de 900 s) y en la espera de los accesos transversales.
- **Medición en la red mock** (30 viajes por estrategia, 1 semáforo):

| Demanda | Base | Prioridad | Ruteo (A*) |
|---|---|---|---|
| 100 % | 15,2 s | 0,8 s | 7,9 s |
| 150 % | 15,5 s | 1,2 s | 8,1 s |

  En la red mock, la demora de fondo casi no cambia (±1 %), porque vaciar la fila del eje principal compensa el corte a la transversal. Hay que **validarlo en la red real**, que tiene muchos semáforos seguidos.
- **Simplificaciones** (`SUPUESTO`): no hay fase de recuperación ni compensación de la transversal, la detección es por arco y no por distancia, y la emergencia no adelanta a los autos (no hay "abrir paso").
