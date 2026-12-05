# Sandbox de tráfico: simulador propio (Santiago)

Decisión: **simulador propio mesoscópico de eventos discretos** (Python), según `PLAN_emergencias.md`. No se usa SUMO.

Razones:
- Control total de la interfaz (flujo, origen, destino) y de los semáforos.
- El estado se puede copiar para correr estrategias distintas con el mismo tráfico.
- Los mapas de calor salen directo de las colas por arco.

## Qué debe hacer el sandbox

1. Mostrar la red real con la ubicación real de semáforos y pares.
2. Permitir elegir cuánto flujo de autos hay.
3. Permitir elegir un vehículo especial, un origen y un destino.
4. Simular el viaje respetando semáforos en rojo, pares y calles llenas, y medir cuánto demora.
5. Mostrar la congestión como mapa de calor (rojo = mucho taco, blanco = poco taco), no como puntos.

## Qué se necesita

| Pieza | Qué se necesita | Fuente real o estimación |
|---|---|---|
| Red vial | Calles, pistas, sentidos, velocidad máxima, giros | OSMnx (OpenStreetMap), real |
| Ubicación de semáforos | Nodos con `highway=traffic_signals` | OSM, real (revisar que no falten cruces) |
| Pares y ceda el paso | Nodos con `highway=stop` y `give_way` | OSM, real; la cobertura en Chile es irregular |
| Fases y tiempos de semáforo | Ciclo, verdes, desfases | Estimado con Webster |
| Flujos de autos | Matriz origen-destino sintética + curva de hora punta | Estimado y calibrado con velocidades observadas |
| Vehículo especial | Origen, destino, ruta según tráfico actual | Lógica propia (A* con tiempo por fila) |
| Reglas de tránsito | Rojo, pare, ceda el paso, capacidad de la calle | Reglas dentro del simulador |

Los semáforos en OSM son solo puntos: no traen fases ni tiempos. La ubicación es real; la programación es estimada.

### Fórmula de Webster (ciclo óptimo)

```
C0 = (1,5 · L + 5) / (1 − Y)
```

- `C0` (ciclo óptimo): duración total del ciclo del semáforo, en segundos.
- `L` (tiempo perdido por ciclo): segundos que se pierden en arranques y despejes, normalmente 4 a 5 s por fase.
- `Y` (suma de razones críticas de flujo): para cada fase crítica, flujo (veh/h) dividido por flujo de saturación (veh/h de verde), y luego se suman.

Verde de la fase `i`: `g_i = (C − L) · y_i / Y`, con `C` (ciclo elegido, en s) e `y_i` (razón flujo/saturación de la fase `i`).

## Reglas de tránsito en el simulador

- **Semáforo en rojo:** un arco solo descarga hacia un movimiento en verde, a ~1 vehículo cada 2 s por pista.
- **Pare:** el vehículo se detiene un tiempo mínimo (por ejemplo, 2 s) y cruza solo si el cruce tiene espacio.
- **Ceda el paso:** cruza si la calle prioritaria no tiene fila en ese instante.
- **Calle llena (spillback):** si el arco siguiente no tiene espacio, el vehículo espera aunque tenga verde. Capacidad de almacenamiento del arco = largo × pistas ÷ ~7 m por vehículo.

## Medir la demora del vehículo especial

El simulador entrega dos tiempos del mismo viaje:

- `T_libre` (tiempo sin tráfico): suma, por cada tramo, del largo dividido por la velocidad máxima.
- `T_real` (tiempo simulado): lo que realmente tardó con semáforos, pares y filas.

**Demora = `T_real` − `T_libre`.**

Además mostrar: cantidad de detenciones, tiempo de espera en cada cruce y tramo más lento. Para ver el efecto del flujo, correr el mismo viaje con distintos niveles de demanda.

## Mapa de calor en vez de puntos

Dos vistas, con un interruptor para alternar:

1. **Calles coloreadas por congestión (la principal).** Cada arco se pinta según su ocupación = autos en la fila ÷ capacidad de almacenamiento del arco. Escala de blanco (vacío) a rojo (lleno). Es el dato más claro y sale directo del simulador.
2. **Mapa de calor difuso** (`HeatmapLayer` de deck.gl). Se alimenta con la posición de los autos, con más peso a los lentos. Es más visual pero menos preciso.

## Interfaz mínima

- Slider de flujo (multiplicador de demanda, por ejemplo 50 % a 150 %) y selector hora punta / hora valle.
- Dos clics en el mapa: origen y destino del vehículo especial.
- Play, pausa y velocidad (1×, 5×, 20×).
- Panel con `T_libre`, `T_real`, demora, detenciones y tramo más lento.
- Interruptor de vista: calles coloreadas, mapa de calor o puntos.

## Por dónde empezar

1. **Red real con semáforos y pares** sobre el mapa, con resumen (nodos, arcos, semáforos, pares, atributos faltantes). Define si el área elegida tiene datos suficientes.
2. **Simulador con tráfico de fondo** y calles coloreadas por ocupación. Con esto ya funciona el mapa de calor.
3. **Vehículo especial** con origen, destino y tiempo de demora.

## Pendiente

- Definir el **centro del área de estudio** (`[lat, lon]`) y el radio. Candidatas: Providencia–Alameda, Irarrázaval, Vicuña Mackenna. Comparar cuántos semáforos y pares tiene cada una en OSM antes de elegir.
- Solicitud de programación de semáforos a la UOCT (en paralelo; mientras tanto se usan tiempos estimados con Webster).
