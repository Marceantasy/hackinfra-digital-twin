# 0018: Vaciado de la ruta (estrategia `prioridad_vaciado`)

- **Fecha / hora:** 2026-12-06, 00:30
- **Estado:** Aceptada (amplía las decisiones 0002, 0006 y 0012)
- **Quién decide:** Mario

## Contexto
La prioridad semafórica (0012) da verde solo en el próximo semáforo, cuando la emergencia ya entró a la cuadra, y
puede quedar atrapada en la fila que ya estaba. La idea inicial era **dosificar**: frenar con anticipación lo que
entra a la ruta. Se probaron dos mecanismos (`research/dosificacion.md`, `vaciado.md`, `combinado.md`; demanda sintética).

## Opciones consideradas
1. **Dosificación de entradas:** quitar verde a los movimientos que van hacia la ruta, k cruces por delante y radio r.
   Con r grande el atasco sube y la ambulancia pierde; el mejor caso (k=5, r=0) tiene mejora dudosa y más ambulancias
   que no llegan. La fila sobre la ruta no baja: el tiempo quitado no se le da a la avenida.
2. **Vaciado:** alargar el verde del acceso de la propia ruta en los k semáforos por delante, hasta que la emergencia
   cruza. La fase que sigue lo paga, conserva al menos 7 s y se mantiene el despeje.
3. **Ambas:** no mejora al vaciado solo y suma atasco en las transversales.

## Decisión
Se adopta el **vaciado** como estrategia `prioridad_vaciado`: ruta estática + prioridad semafórica + vaciado con
**k = 5 y 60 % de verde extra** (`SUPUESTO`, `FLUSH_K`/`FLUSH_W` en `sim/emergency.py`). `POST /trip` la acepta como valor
nuevo de `strategy`; los anteriores no cambian. La dosificación queda en el motor, apagada, como alternativa
descartada (`dose=`) y para reproducir los experimentos.

## Resultados (contra `prioridad` sola, mismo tráfico)
- Punta calibrada (×0,55): ambulancia **−5 s** (−26 %, mediana −2 s), mejora en 53 % de los casos y empeora en 0 %.
- Congestión extrema: **−93 s** (−13 %, mediana −3 s). Red +0,03 %, transversales −0,2 %.
- Atasco y filas son promedios de 900 s: pueden esconder esperas largas y puntuales en una transversal.

## Consecuencias
- El frontend puede sumar la estrategia a su selector (Conso). Falta mostrar los semáforos con verde alargado: la
  respuesta de `/trip` no los informa todavía.
- La compensación posterior a los otros accesos queda **apagada** (`Simulation.dose_compensation = False`): no mejora a la
  ambulancia y en punta calibrada duplicó el aumento de autos en fila (+0,9 % contra +0,45 %).
- El stream de frames informa la fase con `phase_at` y no ve los verdes alargados: con `inject`, el mapa puede mostrar
  rojo en el acceso alargado mientras los autos cruzan. Pendiente (`sim/frames.py`).
- Simplificaciones (`SUPUESTO`): el alargue se suma al verde sin adelantar el inicio; la ruta se fija al salir; k y w se
  eligieron con los mismos datos que se midieron; no se probó con `ruteo_prioridad`.
- Numeración: si otra decisión ya tomó el 0018, renumerar al mergear.
- El alargue deja pasar solo los movimientos con verde en la fase alargada, no todo el acceso (corregido tras la
  revisión: antes, en `data/demo` pasaban movimientos de otra fase en 21 de 46 semáforos; en `data/`, 0 de 70). Con los
  70 semáforos reales las cifras no cambian (re-medido: k=5, w=0,6, 8 semillas, punta calibrada −5,3 s de promedio,
  mediana −1,6 s, red +0,42 %).
