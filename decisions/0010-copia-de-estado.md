# 0010: Copia del estado para comparar estrategias

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** Marcelo (spike del motor, `sim/engine.py`)

## Contexto
La decisión 0002 exige correr las 4 estrategias sobre **el mismo estado de tráfico**. Hay que decidir cómo se "congela" el estado de la simulación para bifurcarlo.

## Opciones consideradas
1. **`copy.deepcopy` del objeto `Simulation`:** es trivial, y como todo el estado (colas, eventos pendientes, RNG, vehículos) vive en ese objeto, la copia queda completa.
2. **Snapshot serializado** (JSON/pickle) + reconstrucción: sirve para guardar escenarios en disco, pero da más trabajo.
3. **Re-simular desde t=0 con la misma semilla:** no necesita copias, pero es lento y obliga a que todo sea determinista desde el inicio.

## Decisión
Opción 1: `sim.copy()` (deepcopy). Reglas para que funcione:
- **Todo el estado vive dentro de `Simulation`**: nada de variables globales, y la aleatoriedad usa siempre `sim.rng` (nunca `random.*` global).
- Los eventos usan un contador entero de secuencia como desempate (no `itertools.count`, que no se copia bien).
- Una estrategia se aplica **sobre la copia** (por ejemplo, reemplazando `copy.signals[...]`) y nunca modifica el original.

**Medición del spike:** con 200 arcos y 3000 vehículos, la copia toma ~40 ms y simular 250 s toma ~20 ms. Alcanza de sobra para bifurcar 4 estrategias en vivo.

## Consecuencias
- Para los escenarios precalculados de respaldo (decisión 0006) se guardan los frames y los resultados, no el estado. Si se necesita persistir el estado, se usa pickle sobre el mismo objeto.
- `tests/test_engine_spike.py::test_copia_de_estado_determinista_e_independiente` garantiza el determinismo y la independencia de las copias.

## Actualización (5 dic, 22:50): copia propia en vez de `deepcopy`
Con la simulación en vivo corriendo por horas, `deepcopy` llegó a tomar 871 ms porque copiaba también los ~17 000 vehículos que ya habían terminado. Ahora `Simulation.copy()` es una copia propia y equivalente:
- Comparte lo que no cambia: los vehículos terminados, los semáforos, las rutas y la estructura de la red.
- Copia solo el estado mutable: colas, eventos, vehículos activos, prioridad y RNG.
- Cualquier atributo nuevo que no esté contemplado se copia con deepcopy, así que el comportamiento por defecto es seguro.
- `tests/test_perf.py` verifica que da exactamente el mismo resultado que `deepcopy`.

Además, la simulación en vivo purga los viajes terminados hace más de 300 s (`sim.purge_completed_s`) y los conserva en contadores. Las copias de medición desactivan la purga. Resultado: la copia toma 8–30 ms y `/trip` 0,25–0,4 s, sin importar cuánto lleve corriendo la demo.
