# 0017: Experimento de agente LLM que regula semáforos para la emergencia

- **Fecha:** 2026-12-05
- **Estado:** Propuesta (experimento); enmendada por la 0023 (el agente pasa a la API y al frontend)
- **Quién decide:** Mario; falta avisar a Marcelo y Conso

## Contexto
Queremos saber si un agente da mejor paso a la ambulancia que los algoritmos que tenemos. La 0008 dejaba Mistral como
extra para después del Hito C y no contemplaba controlar semáforos.

## Opciones
1. Seguir solo con algoritmos.
2. Experimento: Velum Labs (Inkling 2 Mini) decide sobre la recomendación de una regla, sin tocar API ni frontend.

## Decisión
Opción 2. Cada 10 s simulados el agente puede adelantar verdes en la ruta y vaciar calles de salida aguas abajo; no frena
entradas. La regla `anticipada` recomienda. Los límites de seguridad van en el código (`sim/agent.py`).
**Éxito:** menor demora de la emergencia que la mejor política algorítmica, en comparación pareada sobre el mismo tráfico,
sin llegar menos veces.

## Consecuencias
Se adelanta a la condición de la 0008 (reemplazada por la 0021). Contrato 0006 sin cambios. El reloj se detiene mientras el modelo decide
(`SUPUESTO`). A Velum Labs solo se envía estado simulado.
