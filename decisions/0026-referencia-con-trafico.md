# 0026: La referencia de la demo es la ruta con tráfico (tipo Waze)

- **Fecha / hora:** dom 6 dic
- **Estado:** Propuesta
- **Quién decide:** Mario

## Contexto
La "base" de la decisión 0002 es la ruta estática más corta a flujo libre, como un GPS sin tráfico. Un juez puede objetar
que nadie despacha así hoy: cualquier app con tráfico ya esquiva las avenidas cargadas, y la base zigzaguea por calles
locales (`docs/prueba-demo.md`). Con la base estática, la mejora de la demo mezcla dos efectos: el ruteo y la prioridad.

Barrido en la red real (100 % de demanda, 3 semillas × 4 trayectos, mismo estado de tráfico, `python -m sim.sweep`):

| Estrategia | Demora de la emergencia | Δ vs base estática |
|---|---|---|
| base (ruta estática) | 96,8 s | — |
| ruteo (A* con colas, sin prioridad) | 46,3 s | −50,5 s |
| ruteo + prioridad (`anticipada_ruteo`) | 24,2 s | −72,6 s |

Dos tercios de la mejora medida contra la base estática vienen del ruteo, no de los semáforos.

> **Actualización (G6):** tras G3 (la emergencia adelanta la fila, 0027) y G4 (prioridad por ETA, 0022), ruteo + prioridad
> da **6,5 s** a 100 % (el 24,2 s de arriba es del motor anterior): el ruteo explica 56 % de la mejora contra la base
> estática y la prioridad ~40 s. Cifras y fuente en `docs/cifras.md`.

## Opciones consideradas
1. **Cambiar `base` en el motor para que use A*:** invalida todos los experimentos y tests ya medidos.
2. **Dejar `base` y comparar la demo contra `ruteo`:** el motor y los experimentos no cambian; solo la referencia que muestran la API y el frontend.

## Decisión
Opción 2. `ruteo` (A* con las colas del momento, sin prioridad semafórica) es la referencia de `POST /trip` en la vista
comparativa, del turno SAMU y del contador de impacto (`api.main.BASELINE_STRATEGY`, `BASELINE` en `useTrip.js`).
`base` sigue aceptada por la API y en el motor para reproducir los experimentos. En el respaldo sin API, el estimador del
navegador también rutea con tráfico en la referencia.

## Consecuencias
- Los ahorros que muestra la demo bajan: el aporte medido de la prioridad sobre el ruteo es ~40 s (46,3 → 6,5 s con el motor actual, `docs/cifras.md`), no ~90 s.
  Es la cifra honesta para la ficha y el pitch.
- El contador de impacto de la sesión (localStorage) mezcla ahorros medidos con la referencia anterior; se puede reiniciar.
- Las tablas históricas (`research/`) siguen usando `base` y no se regeneran.
