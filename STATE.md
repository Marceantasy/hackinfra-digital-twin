# STATE: marcelo/comparacion

- **Actualizado:** 21:34 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4 · métricas de calles transversales + barrido demanda × estrategia
- **Estado:** en curso
- **Objetivo:** números para el pitch: cuánto gana la emergencia y cuánto le cuesta al resto (¿se traslada el taco a las transversales?)

## Hecho
- Claim y worktree

## En curso / sigue
- `sim/metrics.py`: cola media y máxima en los accesos transversales a la ruta, en los arcos de la ruta, y entradas forzadas en la ventana
- `sim/sweep.py`: demanda 50/100/150 % × semillas × estrategias sobre el mismo estado; CSV + resumen markdown en research/
- Trayectos de emergencia sobre Av. Irarrázaval (23 semáforos) + algunos OD extra

## Archivos y carpetas que toco
- sim/metrics.py (nuevo), sim/sweep.py (nuevo), tests/test_metrics.py (nuevo), research/resultados-comparacion.md (nuevo)
- NO toco sim/emergency.py ni api/main.py (PR #12 de Mario los está cambiando)

## Interfaces que cambio y que afectan a otros
- ninguna por ahora (después se puede exponer en /trip cuando se mergee #12)

## Bloqueos y avisos
- ninguno
