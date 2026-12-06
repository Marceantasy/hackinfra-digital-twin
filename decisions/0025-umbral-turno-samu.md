# 0025: Umbral del turno de llamadas SAMU

- **Fecha:** 2026-12-06
- **Estado:** Aceptada
- **Quién decide:** Marcelo (F2), con el handoff `docs/handoff-funcionalidades.md`

## Contexto
La meta del SAMU es llegar **antes de 8 min** en las patologías tiempo-dependientes (`research/problema.md`), pero esos 8 min incluyen recibir la llamada, despachar y salir. Nuestra área mide ~1,6 km: un viaje dentro de ella dura entre 2 y 4 min. Medir "llegó en menos de 8 min" daría casi siempre 100 % y no diría nada.

## Decisión
- El turno mide el **tramo de viaje urbano ≤ 240 s (4 min)**: la mitad del presupuesto de 8 min (`SUPUESTO`). Además mide la **demora por congestión** (`T_real − T_libre`).
- Cada llamada se mide dos veces sobre el mismo estado del tráfico: **sin prioridad** (`base`, sin inyectar) y **con la estrategia del turno** (inyectada en la simulación en vivo).
- Las llamadas salen de las bases reales de OSM (`research/bases-emergencia.md`): las ambulancias del Hospital de Carabineros y los bomberos de la 1.ª, 2.ª y 5.ª Cía. de Ñuñoa. Van hacia destinos al azar a al menos 500 m. Las horas de llamada son de Poisson, con su propio generador y una semilla.
- **En el pitch:** "de los 8 min que exige el SAMU, cuánto se come el tráfico de este barrio".

## Consecuencias
- El umbral es `SHIFT_THRESHOLD_S` en `api/main.py`. Cambiarlo cambia los porcentajes del panel.
- No es el tiempo de respuesta total del SAMU, y no hay que presentarlo como tal.
- Las dos mediciones de una llamada (sin prioridad y con la estrategia) se hacen una tras otra, como en la vista comparativa. Entre ellas puede colarse un paso del reloj o un despacho manual, así que el estado es el mismo **salvo ese paso**. Si la simulación se reinicia entre la llamada y la medición, la llamada se descarta.
- El turno lleva su propio reloj (`sim.t` + desfase), que no retrocede cuando el ciclo de 2 h reinicia la simulación. Así las llamadas ya medidas siguen contando.
