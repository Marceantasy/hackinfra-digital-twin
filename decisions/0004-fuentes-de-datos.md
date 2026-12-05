# 0004: Fuentes de datos y estimaciones

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** equipo (según `sandbox_simulador_trafico.md`)

## Decisión
| Pieza | Fuente | Tipo |
|---|---|---|
| Red vial (calles, pistas, sentidos, velocidad, giros) | OSMnx / OpenStreetMap | Real |
| Ubicación de semáforos | OSM `highway=traffic_signals` | Real (revisar faltantes) |
| Pares y ceda el paso | OSM `highway=stop` / `give_way` | Real (cobertura irregular en Chile) |
| Fases y tiempos de semáforo | Fórmula de Webster: `C0 = (1,5L+5)/(1−Y)`, `g_i = (C−L)·y_i/Y` | Estimado |
| Flujos de autos | Matriz OD sintética + curva punta/valle, calibrada con velocidades observadas | Estimado |
| Ruta del vehículo especial | A* con costo = tiempo de viaje + fila | Lógica propia |

- Los atributos faltantes (pistas, velocidad) se rellenan por tipo de vía, marcados como `SUPUESTO`.
- Se pide a la UOCT la programación real en paralelo. Si llega, reemplaza a Webster en los cruces que cubra.

## Consecuencias
La ficha y el pitch deben decir explícitamente qué es real (ubicaciones, red) y qué es estimado (tiempos, demanda).
