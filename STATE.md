# STATE: mario/baseline-trafico
- **Quién:** Mario (agente). **Tarea:** la referencia de la demo pasa a ser `ruteo` (A* con tráfico, sin prioridad), no la ruta estática (decisión 0025).
- **Estado:** implementado y commiteado en local; pytest 148 OK, build del front OK. Sin push, PR, claim ni critic.
- **Toca:** `api/main.py` (BASELINE_STRATEGY), `app/src/data/{useTrip,useImpact,offlineTrip}.js`, `app/src/ui/Dispatch.jsx`, `tests/test_api.py`, `decisions/0025`.
- **Falta:** probar en el navegador, PR + critic, sacar STATE.md antes del merge.
