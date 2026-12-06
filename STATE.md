# STATE: mario/eta-congestion

- **Actualizado:** 06:10 (dom 6 dic)
- **Persona:** Mario (con agente)
- **Tarea (ROADMAP):** Fase 4b · E2 (ETA con congestión y techo por progreso)
- **Estado:** en curso
- **Objetivo:** que la ETA del verde anticipado cuente la fila de cada arco de la ruta con la tasa de salida medida, y que el verde se sostenga mientras la emergencia avance.

## Hecho
- Claim de E2 en `main`. Rama basada en `mario/jit-margen` (PR #40, E1, aprobada sin mergear): usa su recálculo por tramo.
- Medido: la ETA de velocidad libre se equivoca ×1,3–1,9 en congestión y ×7–15 en bloqueo.

## En curso / sigue
- Paso 1 hecho y RESULTADO NEGATIVO: ETA con congestión para decidir cuándo forzar el verde empeora (×3 en congestión). Queda documentado en 0020 (sección E2); defaults en "libre".
- Paso 2 (después): techo por progreso en lugar de 60 s fijos.

## Archivos y carpetas que toco
- `sim/engine.py` (`Edge`: tasa medida; `_adapt_eta`, descarga en `_on_try`), `tests/`, `decisions/0020`/`0022`.

## Interfaces que cambio y que afectan a otros
- ninguna prevista (la ETA que usa el verde anticipado y el orden por ETA de la 0022 pasan a ser más realistas).

## Bloqueos y avisos
- Depende de que se mergee la PR #40 (E1). Marcelo toca `sim/engine.py` solo si retoma A1 en el motor.

- Paso 2 hecho (verde por progreso, `ADAPT_PROGRESS=False`): sin ganancia clara, documentado en 0020. Falta: abrir PR + critic cuando Mario lo pida. Avance reducido en atascos lo hace Marcelo en el motor (el paso 1 se retiró del motor para no chocar).
