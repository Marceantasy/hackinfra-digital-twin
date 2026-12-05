# ROADMAP: Sandbox de tráfico con simulador propio (Santiago)

> **Track 02:** ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.
>
> **Nuestro proyecto** ([`sandbox_simulador_trafico.md`](sandbox_simulador_trafico.md)): un gemelo digital de un sector de Santiago. Tiene la red real de OSM con semáforos y pares, y un **simulador mesoscópico propio en Python**. Se puede ajustar el flujo de autos, lanzar un **vehículo especial** de un origen a un destino, medir su **demora (`T_real − T_libre`)** y ver la congestión como **mapa de calor por calle**. Cada estrategia se corre sobre una **copia del mismo estado de tráfico**, así que se comparan con la misma demanda.
>
> **Entregable:** demo reproducible + ficha breve + pitch.

⏱️ **Quedan 17 h** (replanificado el sáb 5 dic a las 19:30; **cierre ~12:30 del dom 6 dic**). Las horas son del reloj. **Este archivo es el tablero de tareas:** antes de trabajar en una tarea, hay que reclamarla (🔒) y luego reportar su estado según el flujo de *Claim y reporte de tareas* en `AGENTS.md`. Ejemplo: `- [ ] Tarea · 🔒 **Mario** · desde 14:20 · rama `mario/mapa``

Cada tarea tiene un **responsable sugerido** entre corchetes (`[Marcelo]`, `[Consu]`, `[Mario]`). Cualquiera puede tomar una tarea libre si la suya está bloqueada o terminada.

## Resumen

| Fase | Horario | Objetivo | Hito de salida |
|---|---|---|---|
| 0. Setup | 19:30–20:00 | Repo, accesos, entorno y contratos | Los 3 tienen el entorno andando y leyeron la decisión 0006 |
| **1. Investigación + elección del área** | **20:00–22:00** | Elegir el área con datos suficientes y validar supuestos | Decisión 0007 (área) y red real en el mapa |
| 2. Tráfico de fondo + calles coloreadas | 22:00–03:30 | El simulador corre con semáforos, pares y colas; la ocupación se ve en el mapa | **Hito A:** mapa de calor de ocupación en vivo |
| 3. Vehículo especial + demora | 03:30–06:30 | Origen y destino con clics, ruta, `T_libre`/`T_real`/demora | **Hito B:** viaje medido de punta a punta |
| 4. Comparación de estrategias | 06:30–08:30 | Misma demanda, distintas estrategias, ¿se traslada el taco? | **Hito C:** tabla y vista comparativa |
| 5. Pulido de la demo | 08:30–10:30 | UI completa, reproducible y estable | Demo en `main` con un solo comando |
| 6. Ficha, pitch y publicación | 09:30–11:30 | Ficha breve, pitch y post público | Ficha en `docs/` y post publicado |
| 7. Buffer y ensayo | 11:30–12:30 | Congelar, grabar el respaldo y ensayar | Tag `v1-demo` y video de respaldo |

Ruta crítica: **red (Consu) → motor (Marcelo) → frames (Marcelo) → mapa (Mario)**. Para no esperarse entre sí, cada uno trabaja con **mocks del contrato de la decisión 0006** desde las 20:00.

**Descanso:** cada uno duerme por turnos ~2 h entre las 01:00 y las 07:00, sin coincidir los tres. Antes de dormir, deja tu estado actualizado en este archivo (⛔/🔒 + nota).

---

## Fase 0: Setup (19:30–20:00)
- [ ] Aceptar las invitaciones, clonar y crear `.env` desde `.env.example` [todos]
- [ ] Esqueleto de carpetas `sim/`, `data/`, `api/`, `app/` y `docs/`, más `requirements.txt` [Marcelo]
- [ ] Esqueleto del frontend: Vite + deck.gl + MapLibre con un mapa base de Santiago [Mario]
- [ ] Revisar y aceptar el contrato de datos (decisión 0006) y generar los archivos mock en `data/mock/` [Marcelo + Mario]

## Fase 1: Investigación + elección del área (20:00–22:00) 🔍
**Datos y área** [Consu]
- [ ] Script `data/extract_network.py` (OSMnx): dado `[lat, lon]` y un radio, exporta `network.geojson` con nodos, arcos, pistas, sentidos, velocidad máxima y control (`traffic_signals`, `stop`, `give_way`)
- [ ] Resumen por área (nodos, arcos, semáforos, pares, ceda el paso, % de atributos faltantes) para **Providencia–Alameda, Irarrázaval y Vicuña Mackenna** → `research/comparacion-areas.md`
- [ ] Elegir el área y el radio → **decisión 0007**
- [ ] Reglas para rellenar atributos faltantes (pistas y velocidad por tipo de vía) documentadas como `SUPUESTO`
- [ ] Enviar en paralelo la solicitud de programación de semáforos a la UOCT

**Investigación del problema** [Consu, con aporte de todos]
- [ ] Contexto: tiempos de respuesta de vehículos de emergencia en Santiago, costo de la congestión y casos de prioridad semafórica en el mundo → `research/problema.md`
- [ ] Velocidades observadas en hora punta y valle en el área (Google/Waze/UOCT/papers) para calibrar → `research/calibracion.md`
- [ ] Terreno: costo de equipar semáforos con prioridad, quién autoriza (UOCT, municipios, MTT), incentivos para la concesión y El Cortijo/Vespucio Norte si aplica → `research/terreno.md`

**Validación técnica** [Marcelo]
- [ ] Spike del motor: cola por arco + descarga en verde con 2 arcos y 1 semáforo, para validar el diseño de eventos discretos
- [ ] Definir cómo se copia el estado (`deepcopy` o snapshot) para correr estrategias con el mismo tráfico

**Visualización con mock** [Mario]
- [ ] Pintar `network.geojson` mock sobre el mapa, con semáforos y pares como íconos
- [ ] Pintar arcos por `occupancy` (escala blanco → rojo) leyendo frames mock

## Fase 2: Tráfico de fondo + calles coloreadas (22:00–03:30)
**Motor** [Marcelo] (`sim/`)
- [ ] Grafo del simulador construido desde `network.geojson`, con capacidad de almacenamiento por arco = largo × pistas ÷ 7 m
- [ ] Bucle de eventos discretos: entrada a un arco, llegada a la cola y descarga (~1 veh / 2 s por pista)
- [ ] Reglas: rojo, pare (2 s + espacio), ceda el paso (calle prioritaria sin fila) y **spillback**
- [ ] Generación de viajes de fondo desde la matriz OD + ruteo por camino más corto
- [ ] Emisión de frames (ocupación por arco y posición de vehículos) según el contrato
- [ ] Tests mínimos de las reglas (rojo bloquea, spillback bloquea, conservación de vehículos)

**Semáforos y demanda** [Consu] (`data/`, `sim/signals.py`)
- [ ] Fases por cruce (agrupar los accesos por eje) y tiempos con **Webster** (`C0 = (1,5L+5)/(1−Y)`, `g_i = (C−L)·y_i/Y`) → `signals.json`
- [ ] Matriz OD sintética + curva de hora punta/valle → `demand.csv`
- [ ] Calibración gruesa: ajustar la demanda para que las velocidades simuladas se parezcan a las observadas

**API y frontend** [Mario] (`app/`), con apoyo de [Marcelo] (`api/`)
- [ ] API FastAPI: `GET /network`, `POST /sim/start`, `WS /sim/stream` [Marcelo]
- [ ] Frontend conectado al WebSocket: calles coloreadas en vivo [Mario]
- [ ] Controles: slider de demanda (50–150 %), selector punta/valle, play/pausa y velocidad 1×/5×/20× [Mario]
- [ ] **Hito A:** mapa de calor de ocupación en vivo sobre el área real

## Fase 3: Vehículo especial + demora (03:30–06:30)
- [ ] Ruteo A* con costo = tiempo de viaje + tiempo esperado de fila según el estado actual [Marcelo]
- [ ] Inyectar el vehículo especial en el estado de la simulación y seguirlo [Marcelo]
- [ ] Métricas del viaje: `T_libre`, `T_real`, demora, detenciones, espera por cruce y tramo más lento → contrato `trip_result` [Marcelo]
- [ ] `POST /trip` en la API [Marcelo]
- [ ] Selección de origen y destino con dos clics en el mapa, ruta dibujada y vehículo destacado [Mario]
- [ ] Panel de resultados del viaje [Mario]
- [ ] Validar que `T_libre` y `T_real` tengan sentido (comparar con Google Maps a la misma hora) [Consu]
- [ ] **Hito B:** viaje medido de punta a punta en la UI

## Fase 4: Comparación de estrategias (06:30–08:30)
Estrategias a comparar (ver decisión 0002): **base** (sin prioridad) vs. **prioridad semafórica** en la ruta del vehículo especial (y **ola verde** si alcanza el tiempo).
- [ ] Correr las estrategias sobre **copias del mismo estado** y con la misma semilla [Marcelo]
- [ ] Métricas para el resto del tráfico: demora total de los autos de fondo y ocupación de las **calles transversales** antes y después, para ver si el taco se traslada [Marcelo + Consu]
- [ ] Barrido de demanda (50/100/150 %) × estrategia, con varias semillas → `outputs/comparacion.csv` [Consu]
- [ ] Vista comparativa lado a lado o con un toggle de estrategia, más una tabla resumen [Mario]
- [ ] **Hito C:** respuesta con números a la pregunta "¿alivia o traslada el taco?"

## Fase 5: Pulido de la demo (08:30–10:30)
- [ ] Vista alternativa de mapa de calor difuso (`HeatmapLayer`, con más peso a los autos lentos) y vista de puntos, con interruptor [Mario]
- [ ] `make demo` (o un script único) que levanta la API y el frontend desde cero; README actualizado [Marcelo]
- [ ] Escenarios precalculados de respaldo por si la simulación en vivo falla [Marcelo]
- [ ] Probar en un computador limpio [Consu]

## Fase 6: Ficha, pitch y publicación (09:30–11:30)
- [ ] Ficha breve de 1 página: problema, área, método (simulador propio + Webster + OSM), resultados, costos, permisos e incentivos → `docs/ficha.md` [Consu]
- [ ] Pitch de 2–3 min alineado con la rúbrica (impacto, originalidad, funciona end-to-end, complejidad técnica) + versión de 60 s para los jueces en la mesa [Mario]
- [ ] Post público con video o GIF de la demo [todos]

## Fase 7: Buffer y ensayo (11:30–12:30)
- [ ] Congelar `main` y crear el tag `v1-demo` [Marcelo]
- [ ] Grabar el video de respaldo de la demo [Mario]
- [ ] Ensayar el pitch 2 veces con cronómetro [todos]

---

## Separación de tareas propuesta

| | **Marcelo**: motor y backend | **Consu**: datos, calibración y terreno | **Mario**: frontend, demo y pitch |
|---|---|---|---|
| Carpetas | `sim/`, `api/` | `data/`, `research/`, `sim/signals.py`, `docs/ficha.md` | `app/`, `docs/pitch` |
| Entrega a los demás | Frames y `trip_result` (contrato 0006), API | `network.geojson`, `signals.json`, `demand.csv` | UI que consume el contrato |
| Depende de | Red de Consu (con el mock mientras tanto) | — | Frames de Marcelo (con el mock mientras tanto) |
| Piezas clave | Eventos discretos, reglas de tránsito, spillback, A*, copia del estado, estrategias | OSMnx, elección del área, Webster, OD sintética, calibración, UOCT, costos y permisos | deck.gl/MapLibre, calles coloreadas, heatmap, clics de origen/destino, controles, panel, video |
| Fase 6 | Tag, respaldo y README | Ficha breve | Pitch y video |

**Puntos de integración** (los tres se juntan 10 min): el **Hito A** (~03:30), el **Hito B** (~06:30) y el **Hito C** (~08:30). **Freeze de features a las 10:30:** después de esa hora solo se corrigen bugs.

## Riesgos y mitigación
| Riesgo | Mitigación |
|---|---|
| El área elegida tiene pocos semáforos o pares en OSM | Comparar las 3 áreas en la Fase 1 y completar a mano los cruces principales, marcados como `SUPUESTO` |
| La UOCT no responde a tiempo | Los tiempos de Webster son el plan principal; la UOCT es un bonus |
| El motor queda lento con muchos autos | Radio chico (~1 km), eventos discretos (no por paso de tiempo) y frames cada N segundos simulados |
| El motor no está listo para el Hito A | Mario sigue con el mock; recortar ceda el paso antes que spillback |
| La demo falla en vivo | Escenarios precalculados y video de respaldo |
| Conflictos de merge | Carpetas por persona, PRs chicos y contrato 0006 fijo |
