# 0022: Varias emergencias en un cruce y tolerancia de la hora estimada

- **Fecha / hora:** dom 6 dic, ~03:30
- **Estado:** Propuesta (B1 mergeada en #36; B2 en la rama `mario/eta-tolerancia`)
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
Medido en un corredor sintético de 2 semáforos con tráfico transversal, inyectando un error en la ETA
(`Simulation.eta_error_s` = estimada − real; negativo = la emergencia llega tarde). 15 fases del ciclo, demora media de la ambulancia:

| Error | Antes (400 / 800 m) | Después (400 / 800 m) | Costo a transversales (800 m) |
|---|---|---|---|
| −40 s (tarde) | 0,3 / 9,1 (máx 34) | 0,3 / 0,3 | +2000 s (verde puesto sin nadie) |
| −20 s (tarde) | 0,3 / 0,3 | 0,3 / 0,3 | +1100 s |
| +20 s (antes) | 23,2 / 5,7 | 8,0 / 5,7 | −660 s |
| +40 s (antes) | 22,9 / 38,5 (máx 73) | 7,8 / 12,2 | −700 s |

Cambios:
- **Llega tarde:** el verde forzado dura `max(inicio + ADAPT_MAX_S, ETA + ADAPT_LATE_S)` (ETA + 30 s, SUPUESTO), no una ventana fija de 60 s.
- **Llega antes:** al llegar a la línea en rojo y sin verde anticipado se pide la prioridad normal (`ADAPT_ON_ARRIVAL`).
- **Observaciones del critic (PR #36):** el vencimiento de una concesión anterior ya no suelta una vigente (se compara `start`); y quien recupera el cruce con verde anticipado y aún va lejos vuelve a su hora (`t_set`) en lugar de recibir el verde al instante.
- **Costo:** equivocarse por defecto (llegar tarde) cuesta a las transversales, porque el verde se pone antes de tiempo. Se mide pero no se corrige: la ETA del motor es cota inferior y el error solo aparece con un estimador externo.

## Consecuencias
- Estado nuevo por emergencia: "esperando prioridad en X" = estar en `_prio_wait[X]`. Lo puede mostrar C1 en el mapa.
- La ETA es cota inferior (velocidad libre): con filas largas el orden por ETA puede diferir del orden real de llegada.
- El contrato (0006) no cambia. Tests: `tests/test_dos_emergencias.py`.
