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
