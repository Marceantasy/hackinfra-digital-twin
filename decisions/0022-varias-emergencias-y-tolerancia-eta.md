# 0022: Varias emergencias en un cruce y tolerancia de la hora estimada

- **Fecha / hora:** dom 6 dic, ~03:30
- **Estado:** Propuesta (parte B1 implementada; la tolerancia de ETA, B2, se completa aquí al implementarla)
- **Quién decide:** Mario

## Contexto
La prioridad semafórica guarda un solo dueño por cruce (`Simulation.preempt[nodo]`). Si una segunda emergencia llegaba
por otro acceso con el cruce ocupado, su pedido se descartaba y nadie lo repetía: al cruzar la primera, la segunda caía
en el ciclo normal y esperaba su rojo (medido: 64 s en la red real, aunque la primera cruzó a los 10 s).

## Opciones consideradas
1. **Orden de llegada al cruce (primero que pide, primero que pasa):** simple, pero una emergencia lejana que ya
   pidió bloquea a otra que llega 40 s antes.
2. **Por ETA, quitándole el cruce al que va más lejos:** la que llega antes pasa primero; la otra espera su turno.
3. **Prioridad entre tipos (bomberos > ambulancia):** no hay base para ordenarlas; se descarta.

## Decisión (B1)
Opción 2. Las emergencias que no logran el cruce quedan en una **cola de espera de prioridad** por nodo (`_prio_wait`):
- Quien pide con el cruce libre lo recibe (despeje de `PREEMPT_CLEAR_S` si su acceso no tiene verde natural).
- Si lo tiene otra de **otro acceso** y la que pide llega al menos `PREEMPT_CLEAR_S` antes (ETA a velocidad libre), se
  lo quita; la desplazada pasa a esperar. Si no, espera.
- Al cruzar la dueña, el cruce pasa a la espera de **menor ETA** (empate: la que pidió antes), con despeje de 4 s; si
  es del **mismo acceso** (misma cuadra) no hay despeje, y así una emergencia no adelanta a otra (A2).
- Los autos de otros accesos siguen en rojo mientras haya emergencias en espera; cuando no queda ninguna el cruce
  vuelve a su ciclo. Nunca se quedan sin prioridad todas ni hay bloqueo mutuo: siempre hay una dueña y la que cruza libera.
- Aplica a `prioridad` (`_maybe_preempt`) y al verde anticipado (`_on_adapt`). `force_green` (agente LLM) sigue
  devolviendo `False` si el cruce está ocupado; el agente reintenta por su cuenta.

## Tolerancia de la ETA (B2)
Pendiente de implementar (adelantar el verde si llega antes; extenderlo hasta un tope si llega después).

## Consecuencias
- Estado nuevo por emergencia: "esperando prioridad en X" = estar en `_prio_wait[X]`. Lo puede mostrar C1 en el mapa.
- La ETA es cota inferior (velocidad libre): con filas largas el orden por ETA puede diferir del orden real de llegada.
- El contrato (0006) no cambia. Tests: `tests/test_dos_emergencias.py`.
