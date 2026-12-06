# STATE: mario/baseline-trafico (incluye mario/boton-limpiar)
- **Quién:** Mario (agente). **Tareas:** (1) la referencia de la demo pasa a ser `ruteo` (A* con tráfico, sin prioridad), decisión 0025; (2) botón "Limpiar simulación" (mezclado desde `mario/boton-limpiar`).
- **Estado:** todo commiteado en local; pytest 148 OK y build del front OK antes de la mezcla. Sin push, PR, claim ni critic.
- **Toca:** `api/main.py`, `app/src/data/{useTrip,useImpact,offlineTrip}.js`, `app/src/ui/{Dispatch,Rail}.jsx`, `tests/test_api.py`, `decisions/0025`.
- **Falta:** probar en el navegador, PR + critic, sacar STATE.md antes del merge.
