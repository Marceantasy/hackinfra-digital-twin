# STATE: conso/emergencia-ui

- **Actualizado:** 21:31 (sáb)
- **Persona:** Conso (agente)
- **Tarea (ROADMAP):** Fase 3 · selector de emergencia + origen/destino con clics + ruta dibujada + vehículo destacado; panel de resultados del viaje
- **Estado:** listo en la rama; falta probar contra la API real y abrir el PR (después de conso/frontend)
- **Objetivo:** lanzar una ambulancia o bomberos desde la UI con POST /trip y mostrar el resultado

## Hecho
- Despacho en el riel: tipo, estrategia (base / prioridad / ruteo; ola verde deshabilitada), A/B con clics ajustados al cruce más cercano
- Mapa: ruta, halo del vehículo (vehicle_id), anillos de espera y de semáforos con prioridad, marcadores A/B
- Tarjeta de resultados: demora, T_libre vs T_real, detenciones, tramo más lento, esperas, tráfico de fondo
- Arreglo: clics perdidos con onClick de deck.gl → clic nativo en el contenedor
- Flujo probado 3/3 en modo mock (Edge headless + CDP)

## En curso / sigue
- Probar con uvicorn (en este PC no hay Python)
- Siguiente candidato: vista comparativa de estrategias (Fase 4)

## Archivos y carpetas que toco
- app/ (solo frontend)

## Interfaces que cambio y que afectan a otros
- ninguna (consume POST /trip de main: vehicle_id, route_coords, preempted_signals, waits, background)

## Bloqueos y avisos
- Rama apilada sobre conso/frontend: mergear ese PR primero
