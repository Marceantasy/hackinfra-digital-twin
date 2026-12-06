# STATE: marcelo/comparacion

- **Actualizado:** 21:50 (sáb)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 4 · métricas de calles transversales + barrido demanda × estrategia
- **Estado:** PR abierto, pasando critic
- **Objetivo:** números para el pitch: cuánto gana la emergencia y cuánto le cuesta al resto (¿se traslada el taco a las transversales?)

## Hecho
- `sim/metrics.py` (transversales, corredor, red, entradas forzadas) + `sim/sweep.py` (CSV + markdown)
- Barrido 108 corridas en ~100 s: research/comparacion.csv + research/resultados-comparacion.md
- Resultado: prioridad −77 s al 50 % sin trasladar el taco; ruteo A* −499 s al 100 %; transversales +2 % como máximo

## En curso / sigue
- critic → merge; después agregar ruteo_prioridad (PR #12 de Mario) al barrido

## Archivos y carpetas que toco
- sim/metrics.py (nuevo), sim/sweep.py (nuevo), tests/test_metrics.py (nuevo), research/resultados-comparacion.md (nuevo)
- NO toco sim/emergency.py ni api/main.py (PR #12 de Mario los está cambiando)

## Interfaces que cambio y que afectan a otros
- ninguna por ahora (después se puede exponer en /trip cuando se mergee #12)

## Bloqueos y avisos
- ninguno
