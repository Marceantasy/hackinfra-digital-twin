# Consolidado de métodos probados (handoff)

**Fecha:** 2026-12-06
**Red:** Irarrázaval (red real OSM)
**Motor:** `sim/` (eventos discretos, mesoscópico)
**Contrato:** decisión 0006 (sin cambios)

## 1. Estrategias del motor (base, sin agente)

| Estrategia | Descripción | Delay medio | Mediana | No llegó |
|---|---|---|---|---|
| base | Webster, sin prioridad | 768.7 s | 139.3 s | 3/24 |
| prioridad | Verde anticipado en ruta (decisión 0012) | 617.7 s | 87.4 s | 3/24 |
| ruteo | A* con colas, ruta más rápida | 96.9 s | 43.5 s | 1/24 |
| ruteo_prioridad | A* + prioridad semafórica (decisión 0015) | **50.5 s** | 16.2 s | 1/24 |

**Resultado:** `ruteo_prioridad` es la mejor política algorítmica. Al 100 % de demanda, la ambulancia pasa de 433 s a 6 s (decisión 0002, decisión 0015). No traslada el taco: cola transversales −0.5 % a −7.4 %.

## 2. Vaciado de la ruta (decisión 0018, mario/dosificacion)

**Mecanismo:** alargar el verde del acceso de la propia ruta en los k semáforos por delante, hasta que la emergencia cruza. k=5, w=0.6 (SUPUESTO).

**Resultados (general125, semillas 4-5, trayectos O→P, P→O, aleatorio 1, aleatorio 2):**

| trayecto | ruteo_prioridad | vaciado_ruteo | vaciado_agente_ruteo |
|---|---|---|---|
| Irarrázaval O→P (4) | 6.5 s | 6.5 s | **3.2 s** |
| Irarrázaval P→O (4) | 159.0 s | 159.0 s | 159.0 s |
| aleatorio 1 (4) | **NO LLEGA** | **NO LLEGA** | **198.1 s** |
| aleatorio 2 (4) | 16.2 s | **10.2 s** | 10.5 s |
| Irarrázaval O→P (5) | 7.5 s | 7.5 s | 7.5 s |
| Irarrázaval P→O (5) | 4.0 s | 4.0 s | 4.0 s |
| aleatorio 1 (5) | 565.3 s | 565.3 s | **445.1 s** |
| aleatorio 2 (5) | 10.7 s | **5.9 s** | 5.9 s |

**Promedios (7 casos donde todas llegaron):**

| política | delay_s | stops | no llegó |
|---|---|---|---|
| ruteo_prioridad | 109.9 | 4.0 | 1 |
| vaciado_ruteo | 108.3 | 3.6 | 1 |
| **vaciado_agente_ruteo** | **90.7** | 3.6 | **0** |

**Hallazgos:**
- El vaciado solo (sin agente) casi no mejora al `ruteo_prioridad` puro: 108.3 s vs 109.9 s en promedio.
- El agente LLM aporta la mejora real: 90.7 s, y llega donde las otras no.
- **aleatorio 1** es el caso con mayor brecha: `ruteo_prioridad` y `vaciado_ruteo` no llegan (semilla 4) o tardan 565.3 s (semilla 5), mientras que `vaciado_agente_ruteo` llega en 198.1 s y 445.1 s.

## 3. Agente LLM (Velum Labs / Inkling 2 Mini)

**Mecanismo:** cada 10 s simulados, el agente recibe la observación de los próximos 6 semáforos de la ruta y las calles de salida aguas abajo, y la recomendación de la regla `anticipada`. Puede adelantar verdes en la ruta y vaciar calles de salida. La prioridad semafórica (decisión 0012) sigue activa siempre.

**Límites de seguridad (en el código, no en el modelo):**
- Solo los semáforos observados.
- Verde anticipado con duración máxima (90 s) y descanso posterior (60 s).
- Nunca se le quita el verde al acceso donde va la emergencia.
- El reloj simulado se detiene mientras el modelo decide (SUPUESTO).

**Resultados (general125, semillas 4-5, trayectos 0-3):**

| política | delay_s | stops | no llegó |
|---|---|---|---|
| anticipada (regla) | 216.1 | 6.0 | 0 |
| agente (Velum Labs) | 224.9 | 5.2 | 0 |
| vaciado_agente_ruteo | 104.2 | 4.0 | 0 |

**Velum Labs:** 146 decisiones, 146 llamadas, 0 errores, 69 se apartan de la recomendación.

**Hallazgos:**
- El agente mejora al `anticipada` en `aleatorio 1` (198.1 s vs NO LLEGA) y `Irarrázaval O→P` (3.2 s vs 6.5 s).
- El agente se aparta de la recomendación en 69/146 decisiones (47 %).
- Con `reasoning_effort: "low"`, el razonamiento es de ~1.4k caracteres (en vez de 26k-56k con el default).

## 4. Dosificación de entradas (experimento 1, descartada)

**Mecanismo:** frenar con anticipación lo que entra a la ruta (k cruces adelante, radio r por BFS, f0=0.8, λ=2, SUPUESTO).

**Resultado:** no entrega mejora fiable. r grande empeora (+1.5 a +3.4 %), la fila de la ruta no baja, la red completa sube. Mejor validada: k=5, r=0, f0=0.5, con compensación: ambulancia −39 s en promedio, pero mediana 0 s, y más ambulancias que no llegan (38 vs 30).

**Decisión:** descartada. La dosificación queda en el motor, apagada, como alternativa para reproducir los experimentos.

## 5. Vaciado + dosificación juntos (experimento 3, descartada)

**Resultado:** la combinación no mejora al vaciado solo y sube el atasco. En punta calibrada: vaciado −5.3 s / red +0.45 % / transversales +1.3 %; ambos −6.1 s / +0.9 % / +5.5 %.

**Decisión:** descartada. El vaciado explica casi toda la ganancia; sumar la dosificación cuesta atasco y transversales.

## 6. Métodos probados (resumen)

| Método | Estado | Mejor política |
|---|---|---|
| base | aceptada | — |
| prioridad | aceptada | — |
| ruteo | aceptada | — |
| ruteo_prioridad | aceptada | **mejor algorítmica** |
| vaciado (k=5, w=0.6) | aceptada (0018) | mejora al prioridad, no al ruteo |
| agente LLM (Velum Labs) | experimento (0017) | mejora al vaciado solo |
| vaciado_agente_ruteo | experimento | ≈ agente_ruteo (la mejora es del agente) |
| vaciado adaptativo | experimento, sin mejora | no supera al fijo |
| dosificación | descartada | — |
| vaciado + dosificación | descartada | — |

## 7. Segunda ronda (6 dic, madrugada): lo que faltaba

Mismos 8 casos (general125, semillas 4-5, trayectos 0-3), comparación pareada.

| política | no llegó | delay_s (7 casos pareados) |
|---|---|---|
| ruteo_prioridad | 1 | 109.9 |
| agente_ruteo (sin vaciado) | 0 | 91.7 |
| vaciado_agente_ruteo (k=5 fijo) | 0 | 90.9 |
| vaciado_adapt_agente_ruteo | 0 | 90.6 |

Sin agente, 16 casos (semillas 4-7): ruteo_prioridad 57.9 s, vaciado_ruteo 56.3 s, vaciado_adapt_ruteo 57.7 s (1 no llegó en las tres).

**Conclusiones**
- **La mejora la aporta el agente**, no el vaciado: `agente_ruteo` ya baja de 109.9 s a 91.7 s y llega en los 8 casos. El vaciado (fijo o adaptativo) suma menos de 1.1 s: dentro del ruido.
- **Vaciado adaptativo** (`flush=(10, 0.6, "adaptive")`: horizonte 150 s, solo accesos con fila, w según ocupación; SUPUESTOS `FLUSH_HORIZON_S`, `FLUSH_OCC_MIN`, `FLUSH_OCC_FULL`) **no mejora al fijo**. Se deja en el motor, apagado por defecto.
- La red no empeora con el agente (cola transversal 30.6-30.7, atraso total +0.1 %).
- **Aviso:** el caso aleatorio 1 (semilla 4) dio 198.1 s en la primera corrida y 592.1 s en la segunda. Repetido dos veces con la caché da 592.1 s exacto, así que **no es no determinismo del LLM** (temperature 0, seed 1, caché por observación): la diferencia viene de otra versión del motor (cambios del vaciado sin commitear en el worktree). No presentar 198.1 s. Las cifras solo valen para el commit y la caché con que se midieron.
- En la última corrida 258 de 294 decisiones salieron de la caché: no es independiente de la anterior.
- Pocos casos (8) y k, w elegidos con los mismos datos: las diferencias de ~1 s no son significativas.

CSV: `agente-ruteo-sin-vaciado.csv`, `vaciado-adaptativo.csv`, `agente-adaptativo.csv`.

## 7b. Lo que sigue pendiente
- Medir en `data/demo` (recorte de Conso) antes de presentar cifras de ahí.
- Más semillas/trayectos para separar `agente_ruteo` de las variantes con vaciado.
- Calibración de demanda: la sintética tiene cerca del doble del tráfico real de punta (usar ×0.50-0.55).

## 8. Archivos clave

| Archivo | Qué hace |
|---|---|
| `sim/engine.py` | Motor de eventos discretos, vaciado (`_update_flush`), anti-bloqueo |
| `sim/emergency.py` | Inyección de emergencia, estrategias |
| `sim/metrics.py` | `measure_strategy` (controller, flush, dose) |
| `sim/agent.py` | VelumPolicy, Controller, límites de seguridad |
| `sim/agent_compare.py` | Comparación pareada de políticas |
| `sim/dose_sweep.py` | Barrido de dosificación y vaciado |
| `decisions/0017` | Experimento de agente LLM |
| `decisions/0018` | Vaciado de la ruta |
| `decisions/0019` | Velum Labs (reemplaza Mistral) |
| `research/agente-vaciado-ruteo.md` | Resultados del experimento mezclado |
| `research/vaciado.md` | Resultados del vaciado (mario/dosificacion) |
| `research/dosificacion.md` | Resultados de la dosificación (descartada) |
| `research/hallazgos.md` | Bloqueo circular, entradas forzadas |
| `research/resultados-comparacion.md` | Barrido de demanda × estrategia |
