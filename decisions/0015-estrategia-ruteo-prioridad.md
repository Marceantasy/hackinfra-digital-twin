# 0015: Estrategia combinada `ruteo_prioridad`

- **Fecha:** 2026-12-05
- **Estado:** Aceptada (amplía las decisiones 0002 y 0006)
- **Quién decide:** Mario

## Contexto
La decisión 0002 fija cuatro estrategias. `ruteo` y `prioridad` fallan en casos distintos: la primera igual espera en rojo y la segunda puede quedar detrás de una fila.

## Opciones consideradas
1. **Dejarlas separadas:** sin cambios al contrato, pero no se ve cuánto suman juntas.
2. **Combinarlas en una estrategia más:** ruta A* con colas y además prioridad semafórica.

## Decisión
Se agrega `ruteo_prioridad` como quinta estrategia. `POST /trip` la acepta como valor nuevo de `strategy`; los valores anteriores no cambian.

## Consecuencias
- El frontend debe sumarla a su selector y las comparaciones pasan a incluirla.
- La ruta se elige una sola vez, al salir, y el A* no considera que habrá verde: puede descartar una ruta directa que con prioridad habría sido más rápida.
