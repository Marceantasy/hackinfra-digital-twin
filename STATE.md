# STATE: mario/jit-margen

- **Actualizado:** 03:35 (dom 6 dic)
- **Persona:** Mario (con agente)
- **Tarea (ROADMAP):** Fase 4b · E1 (verde anticipado justo a tiempo)
- **Estado:** en curso
- **Objetivo:** margen del verde anticipado proporcional al tiempo que falta y `t_set` recalculado en cada tramo, sin empeorar la ETA exacta.

## Hecho
- Claim de E1 en `main`; worktree creado.

## En curso / sigue
- Medir (corredor de B2) margen fijo vs. margen creciente con error de ETA proporcional a la distancia.
- Recalcular `t_set` al entrar a cada cuadra y al llegar a la línea (con generación de eventos para no duplicarlos).
- Dejar el resultado en la decisión 0020 o en una nueva si cambia el margen por defecto.

## Archivos y carpetas que toco
- `sim/engine.py` (`_adapt_set_time`, `_arm_adaptive`, `_on_adapt`), `sim/emergency.py` (margen), `tests/`, `research/`.

## Interfaces que cambio y que afectan a otros
- ninguna prevista (la estrategia `vaciado_adaptativo` sigue con el mismo nombre; cambian sus números).

## Bloqueos y avisos
- Marcelo (A1/A2) toca `sim/engine.py`; los cambios aquí son en la parte del verde anticipado.
