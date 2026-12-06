# STATE: mario/vaciado-v2

- **Actualizado:** 01:15 (dom)
- **Persona:** Mario (agente)
- **Tarea (ROADMAP):** Mejoras del vaciado
- **Estado:** en curso (recién empezada)
- **Objetivo:** vaciado con alargue proporcional a la fila, verde adelantado cuando la ambulancia llega en rojo y k adaptativo

## Hecho
- Vaciado base mergeado (#23, decisión 0018)

## En curso / sigue
- Leer `_update_flush` / `_extensions` y diseñar las tres mejoras; medir con semillas de ajuste distintas a las de evaluación

## Archivos y carpetas que toco
- sim/engine.py, sim/emergency.py, sim/dose_sweep.py, tests/test_dosificacion.py, research/, decisions/ (nueva decisión)

## Interfaces que cambio y que afectan a otros
- ninguna por ahora (posible valor nuevo en `strategy`; se avisa antes)

## Bloqueos y avisos
- `mario/agente-semaforos` (otra sesión de Mario) también toca sim/engine.py y sim/metrics.py y está apilada sobre la dosificación ya squasheada: necesitará rebase
