# STATE: mario/ambulancia-adelanta
- **Quién:** Mario (agente). **Tarea:** la emergencia con la prioridad del cruce pasa al frente de la fila de su acceso (decisión 0027).
- **Estado:** implementado y commiteado en local; pytest 151 OK. Sin push, PR, claim ni critic.
- **Toca:** `sim/engine.py` (`_promote`, `_hand_over_green`, `_on_yield_expire`), `tests/test_adelanta_fila.py`, `tests/test_prioridad.py`, `decisions/0027`.
- **Medido:** demora de la emergencia 21,1 → 6,7 s (24 corridas, red real); esperas con verde concedido 117,6 → 0 s.
- **Falta:** PR + critic, sacar STATE.md antes del merge, regenerar cifras de la ficha.
