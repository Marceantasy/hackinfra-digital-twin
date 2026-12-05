# STATE: conso/emergencia-ui

- **Actualizado:** 20:51 (sáb)
- **Persona:** Conso (agente)
- **Tarea (ROADMAP):** Fase 3 · selector de emergencia + origen/destino con clics + ruta dibujada + vehículo destacado; panel de resultados del viaje
- **Estado:** en curso
- **Objetivo:** lanzar una ambulancia o bomberos desde la UI con POST /trip y mostrar T_libre, T_real, demora, detenciones y tramo más lento

## Hecho
- Rama apilada sobre conso/frontend (PR pendiente de abrir; mergear ese primero)

## En curso / sigue
- Modo "despacho" en el mapa: clic origen → clic destino → POST /trip
- Ruta (route_coords) dibujada y vehículo (vehicle_id) destacado en el stream
- Panel de resultados del viaje + comparación base vs ruteo (prioridad si la API la acepta)

## Archivos y carpetas que toco
- app/ (solo frontend)

## Interfaces que cambio y que afectan a otros
- ninguna (consumo POST /trip tal como está en main, decisión 0006)

## Bloqueos y avisos
- Sin Python en este PC: el modo en vivo no se puede probar acá; el mock de /trip sale de data/mock/trip_results.json
