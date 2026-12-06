# Handoff: funcionalidades nuevas F1, F2 y F4

**Preparado:** 6 dic, 04:30 · por Marcelo (agente) · para Marcelo, Conso y Mario.
**Plazo:** freeze de features a las **11:00**; ficha y pitch desde las 10:00. Si falta tiempo, se corta en este orden: F2 → F1 → F4 (F4 es la más barata y siempre se ve).

| # | Funcionalidad | Qué gana el pitch | Backend | Frontend | Esfuerzo | Responsable sugerido |
|---|---|---|---|---|---|---|
| **F4** | Contador de impacto de la sesión | El impacto queda siempre a la vista ("minutos devueltos" y supervivencia) | No | Sí | ~30 min | Conso (o Marcelo) |
| **F1** | Isócronas de cobertura (4 y 8 min, con y sin prioridad) | "Con prioridad, la 2.ª Cía. llega a un X % más del barrio en 4 min" | `GET /coverage` | Capa + tarjeta | ~1,5 h | Mario (backend) + Marcelo (frontend) |
| **F2** | Turno de llamadas SAMU | Pasa del "un viaje" al **sistema**: % de llamadas dentro de la meta | `/calls/*` | Panel | ~1,5–2 h | Mario (backend) + Conso (panel) |

Reglas de siempre: claim en el `ROADMAP.md`, un worktree por tarea con `STATE.md` y PR + `critic` antes del merge. **Los endpoints nuevos (`GET /coverage`, `/calls/*`) amplían la API del contrato 0006: quien los implemente los registra en `decisions/0006-stack-y-contrato.md`** (como se hizo con los campos extra de `/trip`) y avisa a los tres; si no, el critic bloqueará la PR. **Con el contrato fijo de este documento, el frontend puede avanzar con datos falsos (mock) mientras el backend no esté listo.**

---

## F4: contador de impacto (solo frontend)
**Qué se ve:** una franja fija arriba del mapa, por ejemplo: *"Esta sesión: **4 min 12 s** devueltos a emergencias en 6 despachos · cada minuto en un paro cardíaco ≈ 7–10 % de supervivencia"*.

**De dónde salen los números:** ya existen. Cuando se despacha con una estrategia distinta de `base`, `useTrip` pide además el viaje base sobre el mismo estado (`baseResult`, con `inject: false`) y la vista comparativa los usa (`CompareCard.jsx`). Para cada despacho con comparación:
- `ahorro_s = baseResult.delay_s − result.delay_s`. Se acumula; un ahorro negativo también se suma: si una estrategia empeora, el contador lo muestra.
- `supervivencia_pp = ahorro_min × [7, 10]`. Se muestra como rango y con la fuente: `research/problema.md`.

**Detalles:**
- Un despacho se cuenta una sola vez (clave: `result.vehicle_id`). Los despachos sin comparación (estrategia `base`) no suman.
- Botón para reiniciar el contador. Opcional: persistirlo en `localStorage`.
- Cuando exista F2, sumar también sus llamadas (`/calls/stats`).

**Criterio de aceptación:** el total coincide con la suma de los deltas de `CompareCard` en una sesión de 3 despachos; `npm run build` ok.

---

## F1: isócronas de cobertura
**Qué se ve:** se elige una base (preajustes con `research/bases-emergencia.md`: 1.ª, 2.ª y 5.ª Cía. de Bomberos de Ñuñoa, Hospital de Carabineros) o un punto con clic.
- Las calles se pintan según el **tiempo de llegada desde esa base con el tráfico actual**: degradé de 0 a 8 min, con bordes en 4 y 8 min.
- Interruptor "sin prioridad / con prioridad".
- Tarjeta: *"En 4 min: sin prioridad 38 % de la red · con prioridad 61 %"*. Se refresca cada ~5 s, porque el tráfico cambia.

### Contrato: `GET /coverage?lat=..&lon=..&vehicle_type=ambulancia`
```json
{ "origin_node": "n267337335", "t": 2040.0, "thresholds_s": [240, 480],
  "edges": [ { "edge_id": "e12", "t_base_s": 95.2, "t_prio_s": 61.0 } ],
  "summary": { "base": { "pct_len_4min": 38.1, "pct_len_8min": 81.0 },
               "prioridad": { "pct_len_4min": 61.4, "pct_len_8min": 97.2 } } }
```
- `t_*_s`: tiempo hasta el **final** del arco. Los arcos inalcanzables no se incluyen.
- `pct_len_*`: % del largo total de la red alcanzable dentro del umbral.

### Cómo calcularlo (backend)
1. **Con el candado** (`with mgr._lock:`), tomar el estado y calcular el costo de cada arco. Es rápido (610 arcos). Se hace así para no cruzarse con el bucle en vivo; ver el hotfix #32.
   - **Sin prioridad:** `dynamic_cost(sim, eid)`, de `sim/emergency.py`: tiempo libre + fila × headway + espera media en rojo (r²/2C). Es el mismo costo que usa el ruteo A*.
   - **Con prioridad:** `free_time_s + 0,5 × fila × headway`, sin espera en rojo. `SUPUESTO`: la prioridad vacía la fila de adelante y en promedio la emergencia queda a mitad de la fila. Va marcado en el código y en la ficha.
2. **Fuera del candado** (`asyncio.to_thread`): Dijkstra desde el nodo de origen sobre el grafo dirigido con esos costos, dos veces (base y prioridad).
3. Agregar la respuesta como arriba. Meta: menos de 300 ms.

**Criterios de aceptación (tests):**
- con la red vacía (mock sin tráfico), `t_base ≈ t_prio ≈ tiempo libre`;
- en todo arco, `t_prio ≤ t_base`;
- los tiempos crecen a lo largo de cualquier camino;
- el endpoint no rompe el bucle en vivo (estrés como el de la #32);
- `pytest -q` y `npm run build` ok.

---

## F2: turno de llamadas SAMU
**Qué se ve:** un panel "Turno" con iniciar/detener, llamadas por hora (p. ej. 12) y estrategia.
- Mientras corre, aparecen emergencias solas desde las bases reales hacia destinos al azar dentro del área. La flota de C1 ya las muestra en el mapa.
- Indicadores: llamadas, llegadas, **% dentro del umbral** con la estrategia elegida vs. **sin prioridad**, demora media de cada una y una lista de las últimas llamadas.

**Umbral (`SUPUESTO`, decisión nueva 0023):** nuestra área mide ~1,6 km, así que un viaje dura 2–4 min. La meta del SAMU de 8 min incluye el despacho y la salida. Propuesta: medir el **tramo de viaje urbano ≤ 4 min** (la mitad del presupuesto de 8 min) y además la **demora por congestión**. En el pitch se dice así: *"de los 8 min que exige el SAMU, cuánto se come el tráfico de este barrio"*.

### Contrato
- `POST /calls/start {"rate_per_h": 12, "strategy": "anticipada_ruteo", "mix": {"ambulancia": 0.7, "bomberos": 0.3}, "seed": 7}`
- `POST /calls/stop`
- `GET /calls/stats` →
```json
{ "running": true, "strategy": "anticipada_ruteo", "threshold_s": 240,
  "n_called": 9, "n_arrived": 7,
  "chosen": { "pct_under": 85.7, "mean_delay_s": 12.4, "p90_travel_s": 228 },
  "base":   { "pct_under": 42.9, "mean_delay_s": 71.0, "p90_travel_s": 301 },
  "recent": [ { "vehicle_id": "ambulancia_12", "origin": "2.ª Cía. Bomberos de Ñuñoa", "dest_node": "n123",
                "t_call": 2310.0, "travel_s": 188.0, "delay_s": 9.1, "base_travel_s": 245.0 } ] }
```

### Cómo hacerlo (backend, en `SimManager`)
- Las horas de llamada se generan con un `random.Random(seed)` **propio**. No se usa `sim.rng`, para no alterar el tráfico de fondo ni la reproducibilidad.
- En `_step`, cuando `sim.t` alcanza la próxima llamada, se encola un `asyncio.create_task` que reutiliza **el mismo camino que `POST /trip`** (`mgr.trip`, con su candado y su `busy`). Se mide la estrategia (inyectada) y la base (`inject=False`) para el contrafactual.
- `POST /sim/start` (el slider) detiene el turno y limpia las estadísticas, porque la simulación cambió. **La limpieza va en el handler del endpoint `/sim/start`, no dentro de `SimManager.start()`**: `start()` también se llama al reiniciar el ciclo punta + valle cada 2 h (`_step`), y el turno se cortaría solo.
- **Cuidado:** cada despacho detiene el reloj mientras se calcula (`busy`): 0,23–0,47 s medidos en `docs/prueba-demo.md`. Con 12 llamadas/h a 20× es una cada ~15 s de reloj, así que está bien; limitar `rate_per_h` a 30.

**Criterios de aceptación (tests):**
- con la misma `seed` se obtienen las mismas llamadas;
- `n_arrived ≤ n_called` y los porcentajes son coherentes con `recent`;
- detener y reiniciar funciona;
- estrés: con turno + despachos manuales + slider, el reloj sigue vivo y el log queda sin errores (como la #32).

---

## Lo que aprendimos y conviene no repetir
- **Concurrencia:** todo lo que lea o escriba la simulación en vivo desde un endpoint va con `mgr._lock`, y lo pesado va fuera del candado en `asyncio.to_thread` (hotfix #32).
- **El dibujo no es el motor:** los vehículos se dibujan con `SmoothFrames` (`sim/frames.py`). Las métricas siempre salen del motor.
- **Red:** en la red completa, Irarrázaval / Pedro de Valdivia tiene un punto caliente del modelo (`docs/prueba-demo.md`). Para probar, usar trayectos sobre Irarrázaval o el recorte (`make demo-recorte`).
- **Demo:** `make demo` en `~/hackinfra` (WSL nativo; en OneDrive es lentísimo). Recargar la pestaña después de cada cambio de backend.
