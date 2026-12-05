# 0003: Simulador propio mesoscópico de eventos discretos (no SUMO)

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** equipo (según `sandbox_simulador_trafico.md`, que nace de un plan previo de emergencias; ese plan no está en el repo y lo reemplaza `sandbox_simulador_trafico.md`)

## Contexto
Necesitamos controlar el flujo, el origen/destino y los semáforos desde una interfaz, comparar estrategias con el mismo tráfico y sacar mapas de calor de las colas.

## Opciones consideradas
1. **SUMO:** estándar y microscópico, pero pesado de integrar, con un estado difícil de copiar y poco control fino desde la UI en 20 h.
2. **UXsim / CityFlow:** más livianos, pero igual quedamos atados a su modelo.
3. **Simulador propio mesoscópico (Python, eventos discretos):** control total.

## Decisión
Opción 3. Cada arco tiene una cola FIFO con capacidad de almacenamiento (largo × pistas ÷ ~7 m) y descarga ~1 veh / 2 s por pista hacia los movimientos en verde. Los eventos discretos se manejan con una cola de prioridad.

## Consecuencias
- **Ventajas:** el estado es copiable (`deepcopy`) para correr estrategias con el mismo tráfico, y los mapas de calor salen directo de la ocupación por arco.
- **Riesgos:** hay que implementar y testear las reglas nosotros (ver 0005). La validación se hace contra velocidades observadas, no contra un software certificado.
