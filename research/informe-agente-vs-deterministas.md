# Informe: resultados de las pruebas y el lugar del agente frente a las estrategias deterministas

**Fecha:** dom 6 dic 2026 · **Autor:** Mario (agente) · **Rama:** `mario/agente-semaforos`
**Red:** Av. Irarrázaval y alrededores (OSM real, 70 semáforos, tiempos de Webster estimados)
**Motor:** simulador propio mesoscópico de eventos discretos (`sim/`), no SUMO · **Contrato:** decisión 0006, sin cambios

> **Resumen en tres líneas**
> 1. La mejor política **determinista** es `anticipada_ruteo` (ruta con colas + prioridad semafórica + verde anticipado por regla): 0 emergencias perdidas en 24 casos y nunca peor que `ruteo_prioridad` (6 gana, 0 pierde).
> 2. El agente LLM (Velum Labs, Inkling 2 Mini) **mejora a `ruteo_prioridad`** (91,7 s contra 109,9 s), pero **empata con la regla determinista** que lo guía (92,3 s) y en un caso llega peor (283 s contra 236 s).
> 3. Con la evidencia actual **no se puede afirmar que el agente supere a las estrategias deterministas**. Lo que sí está demostrado es que la familia "anticipación + ruteo" supera a todo lo demás, y que el agente la reproduce de forma segura. La sección 7 dice qué falta para sostener lo contrario.

---

## 1. Qué se probó

Todas las estrategias se miden con **la misma demanda, la misma semilla, el mismo trayecto y el mismo estado de tráfico** (decisión 0010: copia del estado a los 1200 s). Ventana de medición: 900 s desde que sale la emergencia. Métrica principal: **demora de la emergencia** = `T_real − T_libre`, además de detenciones, emergencias que no llegan, cola de las calles transversales y atraso total del tráfico de fondo (para ver si el taco se traslada).

| Política | Qué hace | Tipo | Decisión |
|---|---|---|---|
| `base` | Webster, sin prioridad | determinista | 0002 |
| `prioridad` | Verde anticipado al acercarse la emergencia (ruta estática) | determinista | 0012 |
| `ruteo` | A* con colas: elige la ruta más rápida según las filas | determinista | 0002 |
| `ruteo_prioridad` | A* con colas + prioridad semafórica | determinista | 0015 |
| `anticipada` | `prioridad` + regla que adelanta verdes de la ruta y vacía salidas llenas | determinista | 0017 |
| `anticipada_ruteo` | `anticipada` sobre la ruta de `ruteo_prioridad` | determinista | 0017 |
| `vaciado` | Alarga el verde del acceso de la ruta en los k=5 cruces siguientes (w=0,6) | determinista | 0018 |
| `vaciado_adapt_ruteo` | Igual, con horizonte de 150 s y alargue según la fila | determinista | experimento |
| `dosificacion` | Frena con anticipación lo que entra a la ruta | determinista | descartada |
| `agente_ruteo` | Velum Labs decide cada 10 s, sobre la recomendación de la regla `anticipada`, con `ruteo_prioridad` | **LLM** | 0017 |
| `vaciado_agente_ruteo` | Lo anterior + vaciado k=5, w=0,6 | **LLM** | experimento |
| `vaciado_adapt_agente_ruteo` | Lo anterior con vaciado adaptativo | **LLM** | experimento |

**Cómo decide el agente.** Cada 10 s simulados recibe, en JSON, los próximos 6 semáforos de la ruta y las calles de salida aguas abajo (ocupación, fila, tiempo estimado de llegada, despeje estimado) junto con la recomendación de la regla `anticipada`. Responde qué semáforos pasan a verde y cuáles quedan normales. Parámetros: `temperature: 0`, `random_seed: 1`, `reasoning_effort: "low"`, y caché por observación (misma observación, misma respuesta).

**Límites de seguridad (en el código, no en el modelo):** solo actúa sobre los semáforos observados; el verde anticipado dura como máximo 90 s y tiene 60 s de descanso; nunca quita el verde al acceso por donde va la emergencia; ante error de red, cuota o respuesta inválida, se aplica la recomendación de la regla (146 + 339 + 294 decisiones, 0 errores de API). El reloj simulado se detiene mientras el modelo decide (**SUPUESTO**: en tiempo real habría latencia).

## 2. Resultados de las estrategias deterministas

Fuente: `research/agente-algoritmos.csv` (2 escenarios de demanda × 3 semillas × 4 trayectos = 24 casos). Escenario `general125` = demanda ×1,25 y `general150` = ×1,5 de la demanda sintética. Trayectos: Irarrázaval O→P, Irarrázaval P→O y dos aleatorios largos. Comparación pareada contra `ruteo_prioridad`, solo en los 20 casos en que todas llegaron.

| Política | No llegó (de 24) | Demora media (20 casos) | Mediana | Gana / pierde vs `ruteo_prioridad` | Atraso del fondo vs `ruteo_prioridad` |
|---|---|---|---|---|---|
| base | 3 | 690,4 s | 138,8 s | 0 / 20 | −0,18 % |
| prioridad | 3 | 553,8 s | 70,7 s | 0 / 14 | −0,08 % |
| ruteo | 1 | 95,8 s | 35,4 s | 2 / 12 | −0,21 % |
| ruteo_prioridad | 1 | 54,6 s | 13,4 s | — | — |
| anticipada | 1 | 202,0 s | 41,1 s | 4 / 10 | −0,28 % |
| **anticipada_ruteo** | **0** | **48,1 s** | **11,2 s** | **6 / 0** | +0,05 % |
| vaciado | 3 | 417,1 s | 29,2 s | 3 / 11 | −0,60 % |
| dosificacion | 3 | 512,7 s | 70,2 s | 1 / 14 | +0,41 % |

Lectura:
- **Ruta con colas + prioridad** explica casi toda la mejora: la ambulancia pasa de ~690 s de demora (`base`) a ~55 s. Cada pieza resuelve un problema distinto (decisión 0015): con poca demanda el problema son los rojos; con mucha, las filas.
- **`anticipada_ruteo` es la mejor política determinista**: baja la demora media de 54,6 s a 48,1 s, **no pierde ninguna emergencia** (`ruteo_prioridad` pierde 1) y nunca empeora a `ruteo_prioridad`.
- **No traslada el taco:** el atraso del tráfico de fondo cambia menos de ±0,6 % en todas las políticas con ruteo o prioridad. La cola media de transversales no sube (barrido de 144 corridas en `resultados-comparacion.md`: −0,5 % al 50 %, −7,4 % al 100 %, −0,3 % al 150 % con `ruteo_prioridad`).
- **Descartadas:** `dosificacion` empeora el atasco (+1,5 % a +3,4 % con radio grande) y la ambulancia pierde hasta 51 s; `vaciado` sin ruteo no mejora a `prioridad` de forma fiable y solo ayuda sobre la ruta estática; `vaciado` + dosificación juntos tampoco mejoran al vaciado solo (`research/dosificacion.md`).

## 3. Resultados del agente

Fuentes: `agente-ruteo-sin-vaciado.csv`, `agente-adaptativo.csv`, `agente.csv`. **Solo `general125`, semillas 4 y 5, 4 trayectos = 8 casos.** La tabla pone al agente al lado de la regla determinista sobre exactamente los mismos casos.

### 3.1 Caso por caso (demora de la emergencia, segundos)

| Semilla | Trayecto | `ruteo_prioridad` | `anticipada_ruteo` (regla) | `agente_ruteo` | `vaciado_agente_ruteo` | `vaciado_adapt_agente_ruteo` |
|---|---|---|---|---|---|---|
| 4 | Irarrázaval O→P | 6,5 | 6,5 | **3,2** | 3,2 / 6,5 ¹ | 3,2 |
| 4 | Irarrázaval P→O | 159,0 | 159,0 | 159,0 | 159,0 | 159,0 |
| 4 | aleatorio 1 | **no llega** | **235,7** | 283,3 | 592,1 ¹ | 152,9 |
| 4 | aleatorio 2 | 16,2 | 15,0 | 16,2 | 10,5 | 10,5 |
| 5 | Irarrázaval O→P | 7,5 | 7,5 | 7,5 | 4,2 | 7,5 |
| 5 | Irarrázaval P→O | 4,0 | 4,0 | 4,0 | 4,0 | 4,0 |
| 5 | aleatorio 1 | 565,3 | 447,1 | 446,1 | 446,1 | 446,1 |
| 5 | aleatorio 2 | 10,7 | 7,0 | 5,9 | 5,9 | 5,9 |

¹ Dos corridas distintas dieron valores distintos (ver sección 5).

### 3.2 Promedio en los 7 casos donde todas llegaron

| Política | No llegó (de 8) | Demora media | Mediana | Detenciones medias | Atraso del fondo vs `ruteo_prioridad` |
|---|---|---|---|---|---|
| ruteo_prioridad | 1 | 109,9 s | 10,7 s | 4,00 | — |
| **anticipada_ruteo (regla)** | **0** | **92,3 s** | 7,5 s | 4,00 | ≈ 0 |
| agente_ruteo | 0 | 91,7 s | 7,5 s | 3,71 | +0,08 % |
| vaciado_agente_ruteo | 0 | 90,9 s | 6,5 s | 3,57 | +0,13 % |
| vaciado_adapt_agente_ruteo | 0 | 90,6 s | 5,9 s | 3,43 | +0,08 % |

**Diferencia agente − regla: −0,6 s en promedio sobre 7 casos** (91,7 contra 92,3 s). Con casos que van de 4 s a 447 s, esa diferencia es ruido. En el único caso donde difieren de forma visible (aleatorio 1, semilla 4) el agente llega **peor** que la regla (283,3 s contra 235,7 s). En el resto, el agente gana por 1 a 3 s en 3 casos (3,2 contra 6,5; 5,9 contra 7,0; 446,1 contra 447,1) y pierde por 1,2 s en 1 (16,2 contra 15,0).

### 3.3 Lo que aporta cada pieza adicional

- **Vaciado fijo (k=5, w=0,6) y adaptativo:** suman menos de 1,2 s sobre `agente_ruteo`. Sin agente, 16 casos (semillas 4–7): `ruteo_prioridad` 57,9 s, `vaciado_ruteo` 56,3 s, `vaciado_adapt_ruteo` 57,7 s. **El adaptativo no supera al fijo**; solo baja un 0,3 % el atraso del fondo. Se deja en el motor, apagado por defecto.
- **Cuántas veces cambia el agente la recomendación:** 198 de 339 decisiones (58 %) en `agente_ruteo`. Cambia mucho, pero el resultado medido casi no cambia: o bien esos cambios son neutros, o bien las 10 s de intervalo y los 6 semáforos de horizonte limitan lo que se puede ganar.

## 4. Por qué (todavía) no se puede decir que el agente supera a las deterministas

| Afirmación | ¿La sostienen los datos? |
|---|---|
| El agente mejora a `ruteo_prioridad` (109,9 s → 91,7 s; 0 pérdidas contra 1) | **Sí, pero** la misma mejora la logra la regla `anticipada_ruteo` sin LLM (92,3 s; 0 pérdidas). |
| El agente supera a la mejor política determinista | **No.** Empata en promedio (−0,6 s) y en el caso más difícil queda peor (283 s contra 236 s). |
| El agente "llega donde las otras no" (aleatorio 1, semilla 4) | **Parcial.** Llega donde `ruteo_prioridad` falla, pero la regla también llega, y más rápido. |
| El agente no empeora la red | **Sí.** Cola transversal 30,6–30,7 contra 30,6; atraso del fondo +0,1 %. |
| El agente es seguro | **Sí en lo medido:** 0 errores de API en 779 decisiones, y los límites de seguridad están en el código. |

Una versión previa de este informe (`consolidado-metodos.md`, secciones 2–3) comparaba el agente contra `ruteo_prioridad` y contra `anticipada` **sobre ruta estática**, y concluía que "el agente aporta la mejora real". Esa comparación no era justa: la regla `anticipada_ruteo` no estaba en la tabla. Al incluirla, la ventaja desaparece.

## 5. Advertencias de validez

1. **Muestra pequeña:** 8 casos, 2 semillas, 1 escenario de demanda, trayectos fijos. Las diferencias de ~1 s no son significativas, y los casos no son independientes (comparten semilla y escenario).
2. **Los parámetros se eligieron con los mismos datos** con que se miden (k, w, horizonte, ocupación mínima): sesgo de selección.
3. **El caso aleatorio 1 (semilla 4) es inestable** y domina los promedios: `vaciado_agente_ruteo` dio 198,1 s y 592,1 s en dos corridas. **No es no determinismo del LLM**: repetido dos veces con la caché dio 592,1 s exacto (temperature 0, seed 1, caché por observación). La diferencia viene de **otra versión del motor** (cambios del vaciado sin commitear en el worktree). Las cifras solo valen para el commit y la caché con que se midieron. No citar 198,1 s.
4. **Caché:** en la última corrida 258 de 294 decisiones salieron de la caché; no es una réplica independiente.
5. **El agente ve el mismo estado simulado que la regla.** No hay ruido de sensores ni latencia: el reloj se detiene mientras decide (**SUPUESTO**). Con latencia real de la API (segundos por llamada), la ventaja del agente podría ser menor.
6. **Demanda sintética:** la demanda "100 %" es ~2× la real de punta (calibración de Marcelo, `research/calibracion.md`); usar ×0,50–0,55 para punta. Las cifras de `general125/150` corresponden a congestión extrema.
7. **No se midió en `data/demo`** (recorte de Conso, 46 semáforos), donde el alargue por acceso afecta 21 semáforos (nota del critic sobre la PR #23).
8. **No hay datos reales** de ambulancias para validar `T_libre` ni los tiempos de semáforo (estimados con Webster).

## 6. Argumentos para y en contra de mantener el agente en el producto

**A favor (razonables, no demostrados con las pruebas de hoy):**
- Reproduce a la regla de forma segura (0 errores, sin empeorar la red), así que **no cuesta rendimiento** respecto de la mejor determinista.
- Es la única pieza que puede **incorporar contexto que una regla fija no ve** (por ejemplo un cierre de calle descrito en texto), y se apartó de la regla en el 58 % de las decisiones sin dañar el resultado. *No lo hemos medido*: es una hipótesis.
- Para la rúbrica (originalidad, complejidad técnica) es un componente que una regla sola no muestra, siempre que se presente con honestidad como "agente supervisor con límites de seguridad".

**En contra:**
- **Cuesta más:** llamadas a una API externa (latencia, cuota, disponibilidad) para un resultado equivalente al de una regla de pocas líneas.
- **Menos auditable y menos reproducible** fuera de la caché; el resultado depende de la versión del modelo.
- **Riesgo en la demo en vivo:** si la API falla o se demora, hay que caer a la regla (ya implementado), pero la latencia real no está medida.
- **Seguridad:** para un sistema real, delegar semáforos a un LLM exigiría validación mucho más estricta que la de una regla verificable.

## 7. Recomendación

1. **Para la demo y la ficha, presentar `anticipada_ruteo` como la estrategia determinista ganadora** (−93 % de demora frente a `base` en los casos medidos, sin trasladar el taco) y **al agente como una capa supervisora opcional** que iguala a la regla con límites de seguridad. Decir con claridad que **no la supera** en las pruebas actuales.
2. **No afirmar en el pitch ni en la ficha** que "el agente supera a los algoritmos". Los jueces pueden pedir la tabla de la sección 3.1.
3. **Para sostener que el agente aporta valor** habría que mostrar al menos una de estas tres cosas, midiéndolas contra `anticipada_ruteo` y con más casos (≥ 30 pareados, varias demandas calibradas ×0,5–0,55, mediana y peor caso):
   - una ventaja de promedio con casos que empeoran < 10 %;
   - una ventaja en escenarios con información que la regla no tiene (cierres, accidentes);
   - robustez: que con latencia y errores simulados no pierda frente a la regla.
4. **Decisión pendiente (Mario):** si se mantiene el agente en la demo (con la regla como respaldo automático) o si se presenta solo como experimento documentado. Si se mantiene, registrar esta evidencia en la decisión 0017 (hoy en estado "Propuesta") antes del freeze de las 11:00.

## 8. Reproducir

```bash
# estrategias deterministas (sin API), 2 escenarios × 3 semillas × 4 trayectos
python -m sim.agent_compare --policies base prioridad ruteo ruteo_prioridad anticipada anticipada_ruteo vaciado dosificacion \
  --seeds 4 5 6 --trips 0 1 2 3 --scenarios general125 general150 --csv research/agente-algoritmos.csv

# agente (requiere VELUM_API_KEY en .env), mismos casos de la sección 3
python -m sim.agent_compare --policies ruteo_prioridad anticipada_ruteo agente_ruteo vaciado_agente_ruteo \
  --seeds 4 5 --trips 0 1 2 3 --scenarios general125 --csv research/agente-ruteo-sin-vaciado.csv
```

CSV de origen: `agente-algoritmos.csv`, `agente.csv`, `agente-ruteo-sin-vaciado.csv`, `agente-adaptativo.csv`, `vaciado-adaptativo.csv`. Análisis previos: `resultados-comparacion.md`, `consolidado-metodos.md`, `dosificacion.md`. Decisiones: 0002, 0010, 0012, 0015, 0017, 0018.
