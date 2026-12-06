# Mecanismo de la estrategia `anticipada` (verde anticipado y vaciado de salidas)

**Fecha:** dom 6 dic 2026 · **Código:** `sim/agent.py` (regla y controlador), `sim/engine.py` (`force_green`, `release_green`, prioridad) · **Decisiones:** 0012 (prioridad), 0017 (agente)

Este documento explica cómo funciona la regla determinista `anticipada`, sobre la que el agente LLM decide. Todo lo que dice sale del código; los valores marcados `SUPUESTO` no se calibraron con datos reales.

---

## 1. El problema que resuelve

La prioridad semafórica de la decisión 0012 (`prioridad`) da verde a la ambulancia **cuando entra al arco** que llega al semáforo. Eso tiene un límite que viene del modelo:

- Las filas son **FIFO**: la ambulancia no adelanta a los autos. Si hay una fila de 8 autos delante de ella en la línea de detención, el verde le sirve solo cuando esa fila haya salido.
- Cada auto sale con un **headway** de `2 s / pistas` (`SAT_HEADWAY_S = 2`). Vaciar 8 autos en una pista toma ~16 s, más 4 s de despeje.
- Si esa fila **no puede salir** porque la calle siguiente está llena, el verde no sirve de nada. La fila de la ruta espera a que la calle de adelante se vacíe primero.

Resultado: con la prioridad sola, la ambulancia llega al arco con la fila ya formada y espera a que se despeje. La `anticipada` intenta **empezar a vaciar antes de que la ambulancia llegue**, en dos frentes:

1. **Fila en la ruta:** dar el verde al acceso de la ruta *antes* de que llegue la ambulancia, justo a tiempo para que la fila se haya ido.
2. **Salida llena (spillback):** vaciar las calles aguas abajo, fuera de la ruta, que bloquean a esa fila.

```
        ambulancia ──────────────────────────────►
   ...  [S1]        [S2]        [S3]        [S4]
         │           │ fila de 6  │            │
         │           │ ████████   │       calle de salida llena
         │           │            │       (fuera de la ruta) ──► [X]
   prioridad: verde cuando entra al arco de S_i
   anticipada: verde en S2 ANTES de que llegue, y en [X] para dar espacio
```

## 2. Visión general: quién hace qué

La `anticipada` **no cambia el reloj de los semáforos**. Pide al motor un verde forzado en un cruce y luego lo suelta. Son tres capas:

| Capa | Archivo | Qué hace |
|---|---|---|
| **Observación** | `signals_ahead`, `drains_ahead` (`sim/agent.py`) | Lista los semáforos candidatos y mide fila, tiempos y ocupación. |
| **Regla** | `recommend` (`sim/agent.py`) | Decide cuáles conviene poner en verde ahora. El agente LLM, si está activo, parte de esta recomendación. |
| **Ejecución con límites** | `Controller` (`sim/agent.py`) + `force_green` / `release_green` (`sim/engine.py`) | Aplica los verdes, aplica los límites de seguridad y los suelta. |

```mermaid
flowchart LR
    A[Estado del motor<br/>cada 10 s simulados] --> B[signals_ahead<br/>próximos 6 semáforos de la ruta]
    A --> C[drains_ahead<br/>calles de salida llenas]
    B --> D[recommend<br/>regla anticipada]
    C --> D
    D -->|solo regla| E[Controller]
    D -->|recomendación + observación| F[Agente LLM<br/>Velum Labs]
    F --> E
    E -->|force_green / release_green| G[Motor: preempt]
    G --> H[Verde al acceso de la ruta,<br/>rojo a los demás accesos]
```

## 3. Paso 1: la observación

El `Controller` se activa cada `INTERVAL_S = 10 s` simulados mientras la ambulancia no ha llegado.

### 3.1 Semáforos de la ruta (`signals_ahead`)

Recorre la ruta de la ambulancia desde el arco donde está y toma los **próximos 6 semáforos** (`HORIZON`), **sin el del arco actual** (ese lo atiende la `prioridad`). Para cada uno:

| Campo | Qué es |
|---|---|
| `eta_libre_s` | Segundos hasta que la ambulancia llega al final de ese arco **a velocidad libre**, sumando los tiempos libres de los arcos que le faltan. No considera las filas que va a encontrar. |
| `fila_ruta` | Autos detenidos en la línea del acceso de la ruta. |
| `headway_s` | Tiempo que tarda cada auto en salir (2 s dividido por las pistas). |
| `despeje_estimado_s` | `PREEMPT_CLEAR_S + fila_ruta × headway_s` = 4 s + el tiempo que tarda en irse la fila. |
| `salida_ocupacion` | Ocupación (0 a 1) del arco siguiente de la ruta: cuánto espacio queda para que la fila salga. |
| `fila_transversal` | Autos esperando en los otros accesos del cruce (lo que se castiga si se fuerza el verde). |
| `verde_ahora`, `verde_forzado` | Estado actual del semáforo. |

### 3.2 Calles de salida (`drains_ahead`)

Busca calles **fuera de la ruta** que estén bloqueando a la fila de la ruta:

1. Mira los autos que están en fila en el arco actual de la ambulancia y en los arcos de los semáforos candidatos (autos que van **delante** de ella).
2. Para cada uno, mira a qué calle van a entrar (su siguiente arco). Descarta la calle si ya es parte de la ruta de la ambulancia, si su cruce está en la ruta o si no tiene semáforo al final.
3. Si esa calle está al menos al `DRAIN_SHOW = 0,5` de ocupación y tiene un arco por donde seguir, la vuelve **candidata de tipo `salida`**.
4. Como la fila es FIFO, mientras el auto de la cabeza no pueda entrar a esa calle llena, **toda la fila de la ruta queda detenida** aunque su semáforo esté en verde. Vaciar la salida desbloquea la fila.

Ordena las candidatas por ocupación descendente y se queda con las `MAX_DRAINS = 4` más llenas. Cada una informa su ocupación, su fila, el despeje estimado y cuántos autos de la ruta quieren entrar ahí.

## 4. Paso 2: la regla (`recommend`)

La función es pequeña. Para cada candidato decide `verde` o `normal`:

```python
def recommend(signals):
    return {s["node"] for s in signals
            if (s["salida_ocupacion"] >= DRAIN_GREEN             # si es de tipo "salida"
                if s["tipo"] == "salida"
                else s["fila_ruta"] and s["eta_libre_s"] <= s["despeje_estimado_s"] + MARGIN_S)}
```

**Semáforo de la ruta:** verde si hay fila **y** la ambulancia llega antes de que la fila termine de salir, con una holgura de `MARGIN_S = 15 s`:

```
fila_ruta > 0   y   eta_libre_s ≤ 4 + fila × headway + 15
```

Ejemplo con una pista, 6 autos en fila (headway 2 s): despeje = 4 + 12 = 16 s. Se adelanta el verde cuando la ambulancia está a **31 s o menos** de llegar (16 + 15). Con 2 autos: despeje = 8 s, se adelanta a los 23 s. Sin fila no se adelanta nada; la `prioridad` actúa al llegar.

La idea es dar el verde **en el último momento útil**: si se adelanta demasiado, se detiene sin necesidad a las calles transversales; si se adelanta tarde, la ambulancia llega y la fila aún no se fue.

**Calle de salida:** verde si su ocupación es ≥ `DRAIN_GREEN = 0,8`. Se vacía la salida que está casi llena, para dar espacio a la fila de la ruta.

## 5. Paso 3: la ejecución y sus límites (`Controller`)

En cada paso de 10 s:

1. **Mantenimiento de lo ya forzado.**
   - Si el cruce ya no tiene verde forzado a nombre de esta ambulancia, o la ambulancia ya está en ese cruce (la `prioridad` toma el relevo), se olvida.
   - Si la ambulancia ya llegó a su destino, se sueltan todos los verdes que quedaban a su nombre y el controlador termina (las salidas no se sueltan solas, ver 5.2).
   - Si el verde lleva `MAX_ADVANCE_S = 90 s`, se **suelta** y se bloquea el cruce por `COOLDOWN_S = 60 s`.
2. **Observa** y arma los candidatos (sección 3).
3. Si un cruce con verde forzado **dejó de ser candidato**, lo suelta.
4. **Pide la decisión** a la política (la regla sola o el agente). Para cada candidato:
   - nunca el cruce donde va la ambulancia;
   - si está en el conjunto `verde` y no está bloqueado por descanso, llama a `sim.force_green(...)`; solo si devuelve `True` anota el inicio del verde;
   - si estaba forzado y ya no está en `verde`, lo suelta.

### 5.1 Qué hace `force_green` en el motor

```python
def force_green(self, eid, next_eid, vid):
    node = self.edges[eid].v
    if sig is None or node in self.preempt: return False      # sin semáforo o cruce ocupado (por cualquier emergencia)
    start = self.t if sig.allows((eid, next_eid), self.t) else self.t + PREEMPT_CLEAR_S
    self.preempt[node] = (eid, start, vid)                    # mismo registro que la prioridad
    if vid in self.vehicles: self._promote(self.vehicles[vid], eid)   # la ambulancia pasa al frente de la fila de ese acceso
    if edge.queue: self._push(max(start, edge.next_free_t), "try", (eid,))
```

Es el **mismo mecanismo y despeje que la prioridad** (decisión 0012):
- Si el movimiento ya está en verde, queda en verde. Si está en rojo, recibe verde tras 4 s de despeje (amarillo + todo rojo).
- **Todo el acceso** tiene verde, así que la fila avanza, no solo el primer auto.
- Los **demás accesos del cruce quedan en rojo** mientras dure (en `_on_try`, cualquier acceso distinto del `p_edge` espera en `_preempt_waiters`). Ese es el costo para las transversales.
- `_promote` aplica la decisión 0027 (la emergencia adelanta a los autos de la fila de su acceso). Solo tiene efecto si la ambulancia ya está en la fila de ese acceso y es dueña de la prioridad; en una salida, o con la ambulancia aún lejos, no hace nada. Va detrás de las emergencias que ya iban adelante.
- Si el cruce ya está en `preempt` (verde forzado o prioridad normal, de esta u otra emergencia), `force_green` devuelve `False` y no hace nada; el controlador no anota ese verde.

### 5.2 Cómo se suelta

`release_green(node)` → `_release_preempt(node)`:
- Elimina el registro de `preempt` y anota el intervalo en `preempt_log` (para las métricas).
- Si otra emergencia esperaba ese cruce (`_prio_wait`, decisión 0022), **el cruce pasa a ella** y no vuelve al ciclo; los demás accesos siguen en rojo.
- Si nadie espera, despierta a los accesos que estaban esperando y el semáforo **vuelve a su ciclo normal** en la fase que le corresponde por el reloj, **sin compensar** a las transversales (simplificación de la 0012).

Un verde forzado se suelta cuando:
- **Semáforo de la ruta:** la ambulancia cruza (la `prioridad` toma el relevo), pasan 90 s, deja de ser candidato o la regla/agente deja de pedirlo.
- **Calle de salida:** la ambulancia nunca la cruza, así que solo se suelta por 90 s, porque deja de ser candidata, porque la regla/agente deja de pedirla o porque la ambulancia llega a su destino.

## 6. Relación con la prioridad y con el agente

```
prioridad (0012)   :  actúa CUANDO la ambulancia entra al arco del semáforo (siempre activa).
anticipada (0017)  :  actúa ANTES, a distancia, en los próximos 6 semáforos y en las calles de salida.
agente LLM (0017)  :  recibe la misma observación + la recomendación de `anticipada`; puede añadir o quitar verdes.
```

- La `anticipada` **no reemplaza** a la prioridad: el cruce donde ya está la ambulancia lo sigue manejando la prioridad.
- El agente **no controla otra cosa**: solo decide qué cruces entran al conjunto `verde`. Los límites de seguridad (solo los candidatos observados, 90 s máximo, descanso, nunca el cruce de la ambulancia) están en `Controller` y no dependen del modelo.
- Si la API falla o responde algo inválido, se aplica la recomendación de la regla.
- La `anticipada` es lo que hace el agente cuando "no hace nada distinto": `follow_recommendation` devuelve la recomendación sin cambios.

## 7. Parámetros (todos `SUPUESTO`)

| Parámetro | Valor | Qué controla |
|---|---|---|
| `INTERVAL_S` | 10 s | Cada cuánto se decide. |
| `HORIZON` | 6 | Semáforos de la ruta que se observan. |
| `MARGIN_S` | 15 s | Holgura al decidir adelantar el verde de la ruta. |
| `DRAIN_SHOW` | 0,5 | Ocupación desde la que una salida es candidata. |
| `DRAIN_GREEN` | 0,8 | Ocupación desde la que la regla vacía una salida. |
| `MAX_DRAINS` | 4 | Máximo de salidas observadas. |
| `MAX_ADVANCE_S` | 90 s | Duración máxima de un verde anticipado. |
| `COOLDOWN_S` | 60 s | Descanso tras agotar los 90 s. |
| `PREEMPT_CLEAR_S` | 4 s | Despeje (amarillo + todo rojo) antes de un verde en rojo. |
| `SAT_HEADWAY_S` | 2 s por pista | Tiempo entre autos que salen de una fila. |

Fuentes: ninguna de estas constantes viene de datos de campo. Se eligieron a mano y no se barrieron.

## 8. Limitaciones conocidas

1. **La fila se mide en el instante de la decisión.** `despeje_estimado_s` usa la fila de ese momento; si la fila sigue creciendo hasta que llega la ambulancia, se adelanta tarde. `eta_libre_s` ignora las filas que la propia ambulancia va a encontrar (usa velocidad libre).
2. **Decide cada 10 s.** Un verde puede empezar hasta 10 s tarde respecto del momento óptimo. Para las salidas, `eta_libre_s` es el ETA de la ambulancia al final del arco donde está la fila que quiere entrar ahí, así que también ignora las filas intermedias.
3. **El verde se suelta apenas la fila se vacía.** La regla exige `fila_ruta > 0`: cuando la fila termina de salir, en la siguiente decisión (hasta 10 s después) el verde se suelta aunque la ambulancia aún esté lejos. El semáforo vuelve a su ciclo y puede estar en rojo cuando ella llegue (4 s de despeje), y si la fila vuelve a formarse se vuelve a forzar. Es consecuencia de dar el verde "en el último momento útil".
4. **Las transversales pagan:** mientras el verde está forzado, los demás accesos quedan en rojo y no hay compensación al soltar. En las pruebas, el efecto en el tráfico de fondo fue menor a ±0,6 %, pero se midió como promedio de 900 s, no como espera máxima de una transversal.
5. **Descanso solo por tiempo agotado:** en el código, el bloqueo de `COOLDOWN_S` se aplica únicamente cuando el verde llega a los 90 s, no cada vez que se suelta.
6. **Solo con el cruce libre:** si el cruce ya está en `preempt` (por cualquier emergencia), la petición se ignora.
7. **Sin latencia ni ruido:** el controlador ve el estado exacto del simulador y, con el agente, el reloj se detiene mientras el modelo decide.
8. **Una sola emergencia por vez** en las pruebas del controlador: el motor ya reparte un cruce entre varias (0022), pero la `anticipada` con varias a la vez no se probó.

## 9. Resultados (resumen)

Contra la mejor estrategia sin anticipación (`ruteo_prioridad`), sobre 24 casos (`research/agente-algoritmos.csv`): demora media 48,1 s contra 54,6 s, 0 emergencias perdidas contra 1, y nunca peor (6 gana, 0 pierde). El detalle, la comparación con el agente LLM y las advertencias de validez están en `research/informe-agente-vs-deterministas.md`.

## 10. Dónde mirar en el código

| Qué | Dónde |
|---|---|
| Constantes y prompt | `sim/agent.py:21-48` (constantes en 21-33, prompt hasta 48) |
| Observación de la ruta | `sim/agent.py: signals_ahead` |
| Calles de salida | `sim/agent.py: drains_ahead` |
| Regla `anticipada` | `sim/agent.py: recommend` |
| Controlador y límites | `sim/agent.py: Controller` |
| Agente LLM y caché | `sim/agent.py: VelumPolicy` |
| Verde forzado y su liberación | `sim/engine.py: force_green`, `release_green`, `_release_preempt` |
| Acceso en rojo durante el verde forzado | `sim/engine.py: _on_try` (rama `pre is not None`) |
| Políticas y comparación | `sim/agent_compare.py` (`anticipada`, `anticipada_ruteo`) |
