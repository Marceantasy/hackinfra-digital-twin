# ROADMAP: Sandbox de tráfico para emergencias (Santiago)

> **Track 02:** ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.
>
> **Nuestro proyecto** ([`sandbox_simulador_trafico.md`](sandbox_simulador_trafico.md)): un gemelo digital de un sector de Santiago. Tiene la red real de OSM con semáforos y pares, y un **simulador mesoscópico propio en Python**. Se puede ajustar el flujo de autos, lanzar una **ambulancia o un carro de bomberos** de un origen a un destino, medir su **demora (`T_real − T_libre`)** y ver la congestión como **mapa de calor por calle**. Las estrategias se comparan sobre **copias del mismo estado de tráfico**, es decir, con la misma demanda:
> **base sin prioridad → prioridad semafórica → ruteo inteligente → ola verde.**
>
> **Entregable:** demo reproducible (en vivo + respaldo precalculado) + ficha breve + pitch.

⏱️ **Cierre: 13:00 del dom 6 dic** (replanificado el sáb 5 dic a las 19:30). Las horas son del reloj.

**Este archivo es el tablero de tareas.** No hay roles fijos: cada uno **reclama (🔒) la tarea libre que le toque** según lo que vaya surgiendo y reporta su estado según el flujo de *Claim y reporte de tareas* en `AGENTS.md`. Ejemplo: `- [ ] Tarea · 🔒 **Mario** · desde 14:20 · rama `mario/mapa``. Cuando termines una tarea, toma la siguiente libre de la fase actual, de preferencia en la **ruta crítica**.

## Resumen

| Fase | Horario | Objetivo | Hito de salida |
|---|---|---|---|
| 0. Setup | 19:30–20:00 | Repo, entorno y mocks del contrato | Los 3 tienen el entorno andando |
| **1. Investigación + elección del área** | **20:00–22:00** | Elegir el área con datos suficientes y validar supuestos | Decisión 0007 (área) y red real en el mapa |
| 2. Tráfico de fondo + calles coloreadas | 22:00–03:30 | El simulador corre con semáforos, pares y colas; la ocupación se ve en el mapa | **Hito A:** mapa de calor de ocupación en vivo |
| 3. Emergencia + demora | 03:30–06:30 | Origen y destino con clics, ruta, `T_libre`/`T_real`/demora | **Hito B:** viaje de ambulancia medido de punta a punta |
| 4. Comparación de estrategias | 06:30–09:00 | Las 4 estrategias, misma demanda, ¿se traslada el taco? | **Hito C:** tabla y vista comparativa |
| 5. Pulido de la demo (+ Velum Labs opcional) | 09:00–11:00 | UI completa, reproducible y estable | Demo en `main` con un solo comando |
| 6. Ficha, pitch y publicación | 10:00–12:00 | Ficha breve, pitch y post público | Ficha en `docs/` y post publicado |
| 7. Buffer y ensayo | 12:00–13:00 | Congelar, grabar el respaldo y ensayar | Tag `v1-demo` y video de respaldo |

**Ruta crítica:** red OSM → motor de simulación → frames → mapa en vivo. Para no esperarse entre sí, se trabaja con **mocks del contrato de la decisión 0006** desde las 20:00.

**Freeze de features a las 11:00:** después de esa hora solo se corrigen bugs.

**Descanso:** cada uno duerme por turnos ~2 h entre las 01:00 y las 07:00, sin coincidir los tres. Antes de dormir, deja tu estado actualizado en este archivo (⛔/🔒 + nota).

---

## Fase 0: Setup (19:30–20:00)
- [ ] Aceptar las invitaciones, clonar y crear `.env` desde `.env.example` (los 3)
- [x] Esqueleto de carpetas `sim/`, `data/`, `api/`, `app/` y `docs/`, más `requirements.txt` · ✅ **Marcelo** · 20:04 · PR #1
- [x] Esqueleto del frontend: Vite + React + deck.gl + MapLibre con un mapa base de Santiago · ✅ **Conso** (agente) · 23:51 · PR #21
- [x] Generar los archivos mock del contrato (0006) en `data/mock/` · ✅ **Marcelo** · 20:04 · PR #1

## Fase 1: Investigación + elección del área (20:00–22:00) 🔍
**Datos y área**
- [x] Script `data/extract_network.py` (OSMnx): dado `[lat, lon]` y un radio, exporta `network.geojson` con nodos, arcos, pistas, sentidos, velocidad máxima y control (`traffic_signals`, `stop`, `give_way`) · ✅ **Mario** · 20:45 · PR #9
- [x] Resumen por área (nodos, arcos, semáforos, pares, ceda el paso, % de atributos faltantes) para **Providencia–Alameda, Irarrázaval y Vicuña Mackenna** → `research/comparacion-areas.md` · ✅ **Mario** · 20:45 · PR #9
- [x] Elegir el área y el radio con esos datos → **decisión 0007** · ✅ **Mario** · 20:45 · PR #9
- [x] Reglas para rellenar atributos faltantes (pistas y velocidad por tipo de vía) documentadas como `SUPUESTO` · ✅ **Mario** · 20:45 · PR #9
- [x] Ubicar las bases de SAMU y bomberos (compañías) cercanas al área, para usarlas como orígenes realistas de la demo · ✅ **Marcelo** · 23:54 · PR #19 (`research/bases-emergencia.md`)
- [ ] Enviar en paralelo la solicitud de programación de semáforos a la UOCT

**Investigación del problema**
- [x] Contexto: tiempos de respuesta de SAMU y bomberos en Santiago, costo de cada minuto de demora, congestión en el área y casos de prioridad semafórica para emergencias en el mundo → `research/problema.md` · ✅ **Marcelo** · 23:50 · PR #18 · en PR, pasando critic · en PR, pasando critic
- [x] Velocidades observadas en hora punta y valle en el área (Google/Waze/UOCT/papers) para calibrar → `research/calibracion.md` · ✅ **Marcelo** · 23:50 · PR #18 · en PR, pasando critic
- [x] Terreno: costo de equipar los semáforos con prioridad (emisores en los vehículos y receptores en los cruces), quién autoriza (UOCT, municipios, MTT) e incentivos o rol de la concesión → `research/terreno.md` · ✅ **Marcelo** · 23:50 · PR #18

**Validación técnica**
- [x] Spike del motor: cola por arco + descarga en verde con 2 arcos y 1 semáforo, para validar el diseño de eventos discretos · ✅ **Marcelo** · 20:06 · PR #3
- [x] Definir cómo se copia el estado (`deepcopy` o snapshot) para correr estrategias con el mismo tráfico · ✅ **Marcelo** · 20:06 · PR #3 (decisión 0010)
- [x] Pintar `network.geojson` mock sobre el mapa, con semáforos y pares como íconos · ✅ **Conso** (agente) · 23:51 · PR #21
- [x] Pintar arcos por `occupancy` (escala blanco → rojo) leyendo frames mock · ✅ **Conso** (agente) · 23:51 · PR #21

## Fase 2: Tráfico de fondo + calles coloreadas (22:00–03:30)
**Motor** (`sim/`)
- [x] Grafo del simulador construido desde `network.geojson`, con capacidad de almacenamiento por arco = largo × pistas ÷ 7 m · ✅ **Marcelo** · 20:15 · PR #4
- [x] Bucle de eventos discretos: entrada a un arco, llegada a la cola y descarga (~1 veh / 2 s por pista) · ✅ **Marcelo** · 20:15 · PR #4
- [x] Reglas: rojo, pare (2 s + espacio), ceda el paso (calle prioritaria sin fila) y **spillback** · ✅ **Marcelo** · 20:15 · PR #4
- [x] Generación de viajes de fondo desde la matriz OD + ruteo por camino más corto · ✅ **Marcelo** · 20:15 · PR #4
- [x] Emisión de frames (ocupación por arco y posición de vehículos) según el contrato · ✅ **Marcelo** · 20:15 · PR #4
- [x] Tests mínimos de las reglas (rojo bloquea, spillback bloquea, conservación de vehículos) · ✅ **Marcelo** · 20:15 · PR #4
- [x] Romper los bloqueos circulares por spillback en la red real (a demanda 100 % se atascan 332 viajes para siempre) · ✅ **Marcelo** · 21:12 · PR #11
- [x] Optimizar la simulación en vivo: purgar vehículos terminados (la memoria crece sin límite y `/trip` pasa de 0,7 s a 2,8 s tras 2 h) + copia rápida del estado en vez de `deepcopy` · ✅ **Marcelo** · 22:39 · PR #17 (`/trip` 0,25–0,4 s estable)

**Semáforos y demanda** (`data/`, `sim/signals.py`)
- [x] Fases por cruce (agrupar los accesos por eje) y tiempos con **Webster** (`C0 = (1,5L+5)/(1−Y)`, `g_i = (C−L)·y_i/Y`) → `signals.json` · ✅ **Mario** · 20:45 · PR #9
- [x] Matriz OD sintética + curva de hora punta/valle → `demand.csv` · ✅ **Mario** · 20:45 · PR #9
- [x] Calibración gruesa: ajustar la demanda para que las velocidades simuladas se parezcan a las observadas · ✅ **Marcelo** · 00:32 · PR #25 (5200 veh/h: 100 % = punta real; decisión 0019)

**API y frontend** (`api/`, `app/`)
- [x] API FastAPI: `GET /network`, `POST /sim/start`, `POST /sim/control`, `WS /sim/stream` · ✅ **Marcelo** · 20:24 · PR #5
- [x] Frontend conectado al WebSocket: calles coloreadas en vivo · ✅ **Conso** (agente) · 23:51 · PR #21
- [x] Controles: slider de demanda (50–150 %), selector punta/valle, play/pausa y velocidad 1×/5×/20× · ✅ **Conso** (agente) · 23:51 · PR #21
- [ ] **Hito A:** mapa de calor de ocupación en vivo sobre el área real

## Fase 3: Emergencia + demora (03:30–06:30)
- [x] Tipos de vehículo de emergencia: `ambulancia` y `bomberos` (los bomberos son más largos y ocupan más espacio en la cola) (`sim/`) · ✅ **Marcelo** · 20:33 · PR #6
- [x] Ruteo: camino más corto estático + A* con costo = tiempo de viaje + fila esperada según el estado actual (`sim/`) · ✅ **Marcelo** · 20:33 · PR #6
- [x] Inyectar el vehículo de emergencia en el estado de la simulación y seguirlo (`sim/`) · ✅ **Marcelo** · 20:33 · PR #6
- [x] Métricas del viaje: `T_libre`, `T_real`, demora, detenciones, espera por cruce y tramo más lento → contrato `trip_result` (`sim/`) · ✅ **Marcelo** · 20:33 · PR #6
- [x] `POST /trip` en la API (`api/`) · ✅ **Marcelo** · 20:33 · PR #6
- [x] Selector de tipo (ambulancia/bomberos), origen y destino con dos clics, ruta dibujada y vehículo destacado (`app/`) · ✅ **Conso** (agente) · 23:57 · PR #20
- [x] Panel de resultados del viaje (`app/`) · ✅ **Conso** (agente) · 23:57 · PR #20
- [ ] Validar que `T_libre` y `T_real` tengan sentido (comparar con Google Maps a la misma hora)
- [ ] **Hito B:** viaje de ambulancia medido de punta a punta en la UI

## Fase 4: Comparación de estrategias (06:30–09:00)
Todas se corren sobre **copias del mismo estado** con la misma semilla (decisión 0002). Se implementan **en este orden**; si falta tiempo, se cortan desde el final:
- [x] **1. Base sin prioridad:** tiempos de Webster; la emergencia espera como cualquier otro auto (es el escenario actual) · ✅ **Marcelo** · 20:33 · PR #6 (`strategy=base`)
- [x] **2. Prioridad semafórica:** verde anticipado en los cruces de la ruta cuando se acerca la emergencia, y luego retorno a la programación normal · ✅ **Marcelo** · 20:40 · PR #7 (decisión 0012)
- [x] **3. Ruteo inteligente:** A* con colas en tiempo real vs. la ruta más corta estática · ✅ **Marcelo** · 20:33 · PR #6 (`strategy=ruteo`)
- [ ] **4. Ola verde en el corredor:** desfases coordinados a lo largo de la ruta
- [x] Estrategia combinada `ruteo_prioridad`: ruta A* con colas + prioridad semafórica · ✅ **Mario** · 21:36 · PR #12
- [x] Anotar hallazgos del modelo (bloqueo circular y entradas forzadas) → `research/hallazgos.md` · ✅ **Mario** · 21:38 · PR #13
- [x] Métricas del tráfico de fondo en cada estrategia: demora total, viajes completados/pendientes y ocupación de las **calles transversales** antes y después (¿se traslada el taco?) · ✅ **Marcelo** · 21:43 · PR #14 (`research/resultados-comparacion.md`)
- [x] Barrido de demanda (50/100/150 %) × estrategia, con varias semillas → `outputs/comparacion.csv` · ✅ **Marcelo** · 21:43 · PR #14 (`research/resultados-comparacion.md`)
- [x] Barrido con las 4 estrategias (incluye `ruteo_prioridad`) + ajustes del critic de la PR #14 (trayectos sobre Irarrázaval, sin duplicados, notas de cálculo) · ✅ **Marcelo** · 21:57 · PR #15
- [x] Dosificación móvil: restringir con anticipación las entradas hacia la ruta alrededor de una "ambulancia futura" (lookahead de k cruces, radio r por BFS); ajustar k y r con simulaciones (`sim/`) · ✅ **Mario** (agente) · PR #23 (dosificación descartada; quedó el vaciado `prioridad_vaciado`, decisión 0018)
- [x] Mejoras del vaciado: alargue proporcional a la fila (con tope en `MIN_GREEN_S`), adelantar el verde recortando la fase anterior cuando la ambulancia llega en rojo, y k adaptativo según el tiempo de descarga (`sim/`; evaluación con semillas distintas a las de ajuste) · ✅ **Mario** (agente) · PR #28 (estrategia `vaciado_adaptativo`, decisión 0020)
- [x] Agente (LLM Velum Labs / Inkling 2 Mini) que regula los semáforos para despejar el paso a la ambulancia, recibiendo la recomendación del algoritmo; compararlo con las estrategias actuales (`sim/`) · ✅ **Mario** (agente) · PR #34 (el agente iguala a la regla `anticipada_ruteo`, la mejor determinista, y no la supera; ver `research/informe-agente-vs-deterministas.md`, decisión 0017)
- [x] Luces coherentes en el mapa: la emergencia nunca se ve pasando en rojo (el mapa muestra el verde de la prioridad y el dibujo no cruza tarde) · ✅ **Marcelo** · 01:28 · PR #29 (240/242 pasos en verde)
- [x] 🚑 Hotfix: el bucle en vivo moría (y /trip fallaba) si se movía el slider durante el precalentamiento · ✅ **Marcelo** · 01:50 · PR #32
- [x] Vista comparativa en la UI (toggle de estrategia o lado a lado) y tabla resumen · ✅ **Conso** · 02:09 · PR #31
- [ ] **Hito C:** respuesta con números: cuánto gana la emergencia y cuánto le cuesta al resto del tráfico

## Fase 4b: Robustez — avance gradual y casos borde (03:00–08:30)
Plan acordado el 6 dic a las 02:45. Cada tarea tiene un **criterio de aceptación** que se verifica con un test o con una medición. Los responsables son sugerencias: se reclaman como siempre (🔒). Orden: primero A1 y B1, que la demo necesita; B2, A2 y C1 en paralelo; D al final.

**Contratos que se fijan primero** (03:00–03:20, decisión **0022**, Propuesta; la escribe quien reclame B1): política de **varias emergencias en un mismo cruce** y **tolerancia de la hora estimada (ETA)**. Así backend y frontend avanzan en paralelo.

### A. Avance gradual (backend + dibujo)
- [x] **A1. Avance gradual en calles congestionadas** *(sugerido: Marcelo)*. Hoy un vehículo en una fila larga se queda quieto mucho rato y de repente salta. Esto pasa porque el motor descarga la fila de a un auto (2 s por pista) y, con spillback, la fila entera espera hasta que se libera espacio adelante. · ✅ **Marcelo** · 02:56 · PR #35 (las detenciones largas al 130 % son spillback del motor: queda como posible tarea de motor)
  - **Motor:** la cola avanza al ritmo real de salida del arco (tasa medida, promedio móvil), no a saltos. El dibujo de cada vehículo en la fila "repta" hacia su puesto según el tiempo estimado hasta que le toque salir.
  - **Spillback:** si el arco siguiente libera espacio de a poco, la fila de atrás se compacta de a poco.
  - **Criterio:** en una fila con spillback, ningún vehículo dibujado queda >15 s detenido mientras la fila de adelante avanza; no hay saltos >3 m por frame en filas (hoy son de 7 m); y las demoras medidas por el motor no cambian (test de equivalencia contra el barrido).
- [x] **A2. Una emergencia nunca adelanta a otra** *(sugerido: Marcelo)*. · ✅ **Marcelo** · 02:56 · PR #35 (la 2.ª ambulancia no re-pide prioridad: es B1)
  - [x] 🐞 Bug A2: una ambulancia se dibuja adelantando a otra cuando la de adelante ya cruzó en el motor (base+base+prioridad: 34 frames) · ✅ **Marcelo** · 03:47 · PR #41
  - **Motor:** ya es FIFO en la fila; falta garantizarlo en la prioridad. Si dos emergencias van en la misma cuadra, la de atrás no puede pedir el verde para pasar primero.
  - **Dibujo:** `SmoothFrames` hoy puede reordenarlas (alcance hasta 2× o salto al cruzar). Se agrega una restricción de orden en la misma cuadra.
  - **Criterio:** test con 2 ambulancias en la misma ruta separadas por 3–10 s, en las 6 estrategias. En ningún frame la de atrás se dibuja delante y siempre llega después o a la par.

### B. Casos borde de la prioridad (backend)
- [x] **B1. Dos emergencias que se cruzan** *(sugerido: Mario)* · ✅ **Mario** (agente) · 02:56 · PR #36.
  - **Bug medido:** con dos ambulancias que llegan al mismo cruce por accesos distintos, la segunda espera **64 s en rojo** aunque la primera ya cruzó a los 10 s. Hoy la prioridad solo se pide al entrar a la cuadra (`_maybe_preempt`) y, si el cruce está ocupado, no se vuelve a pedir.
  - **Política (0022):** se atiende primero la que llega antes (ETA); la otra queda **en espera de prioridad** y la recibe apenas se libera el cruce (+4 s de despeje). Nunca se quedan sin prioridad las dos ni hay bloqueo mutuo.
  - **Criterio:** test de cruce en X. La segunda espera como máximo lo que tarda en cruzar la primera + despeje (≈ 10 s), no 64 s. Sin deadlock con 3 emergencias en 3 accesos.
- [x] **B2. Tolerancia a errores de la hora estimada (±20 s)** *(sugerido: Mario; afecta a `vaciado_adaptativo` y la estrategia anticipada)* · ✅ **Mario** (agente) · 03:12 · PR #37.
  - **Si llega antes:** se adelanta el verde (se cae en la prioridad normal al entrar al acceso) sin esperar el `t_set` calculado.
  - **Si llega después:** el verde forzado se **extiende** mientras la emergencia esté en camino, hasta un tope (p. ej. ETA + 30 s). Si no llega, se libera y se vuelve al ciclo, para no ahogar a las transversales indefinidamente.
  - **Criterio:** test que retrasa o adelanta la emergencia en ±20 s (bloqueo temporal en un arco previo). La demora extra respecto del caso sin error es ≤ despeje + 5 s. Ningún verde forzado dura más que el tope, y se mide el costo en las transversales.

### C. Frontend
- [x] **C1. Varias emergencias en pantalla** *(sugerido: Conso)*. Cada emergencia con identificador y color propios (ambulancia 1 y 2, bomberos), su ruta, su ETA y su estado: "con prioridad", "esperando prioridad en X" o "en fila". Los cruces en espera de prioridad se marcan. · ✅ **Conso** (agente) · 03:37 · PR #38
  - **Criterio:** se despachan 2 emergencias que se cruzan y en el mapa se entiende cuál pasa primero y por qué.
- [x] **C2. Escenarios de casos borde con un clic** *(sugerido: Conso o Marcelo)*. Botones del tipo "Dos ambulancias se cruzan en Irarrázaval / Pedro de Valdivia", "Ambulancia que llega 20 s tarde" y "Bomberos de la 2.ª Cía. → oriente". Usan las bases reales (`research/bases-emergencia.md`). También sirve como guion para el pitch. · ✅ **Conso** (agente) · 03:42 · PR #39

### E. Verde anticipado justo a tiempo
- [x] **E1. Margen proporcional a la distancia y recálculo en cada tramo** · ✅ **Mario** (agente) · 07:00 · PR #40. Pedir el verde lo más tarde posible: el margen del `vaciado_adaptativo` crece con el tiempo que falta (la ETA lejana es más incierta) y el `t_set` se recalcula al entrar a cada cuadra y al llegar a la línea (hoy solo se reprograma si va más lenta). **Criterio:** con error de ETA proporcional a la distancia, mismo o menor demora de la ambulancia que el margen fijo de 9 s y menos verde forzado sin uso (costo a las transversales); la ETA exacta no empeora.

- [x] **E2. ETA con congestión y techo por progreso** · ✅ **Mario** (agente) · 07:00 · PR #43. La ETA del verde anticipado es de velocidad libre y se equivoca ×1,3–1,9 en congestión y ×7–15 en bloqueo (medido). **Paso 1:** ETA con congestión (tiempo de cada arco = libre + autos delante × tasa de salida medida, sumado por toda la ruta). **Paso 2:** el verde se mantiene mientras la emergencia avance por la fila y se suelta solo si no progresa. **Criterio:** error de ETA ≤ ×1,2 en `general125` y mucho menor en bloqueo; la demora de la ambulancia no empeora en `calibrado`.

- [x] **E3. Mejor método en la API y el frontend** · ✅ **Mario** (agente) · PR #45 (decisión 0023). Exponer `anticipada_ruteo` (regla, la mejor determinista medida) y `agente_ruteo` (Velum, con la regla de respaldo) como estrategias de `POST /trip`, con el controlador de `sim/agent.py` corriendo en `run_trip` y en la simulación en vivo; sumarlas al selector del frontend y al modo sin API. Las demás variantes (vaciado, dosificación) quedan descartadas y no se agregan al selector. **Criterio:** `anticipada_ruteo` no empeora a `ruteo_prioridad` sobre el mismo estado y el agente cae a la regla si falla la API.

- [x] **E4. Replanificar la ruta en el camino, aviso previo y verde propagado** · ✅ **Mario** (agente) · 05:26 · PR #49 (decisión 0024). Resultado: la replanificación y el aviso previo no dan ganancia fiable (apagados); el verde propagado mejora un poco a `anticipada_ruteo` (`anticipada_ruteo_spill`, solo en el motor, fuera de la API). Pendiente aparte: que `run_trip` informe `arrived: false` en vez de lanzar error cuando no llega en 3600 s.

- [x] **E5. Retener los afluentes de los arcos llenos (hold and push)** · ✅ **Mario** (agente) · 05:24 · descartado, sin PR: no mejora a `anticipada_ruteo_spill` (±2 s) y sube la demora de la red hasta +0,4 %. Experimento reproducible en la rama `mario/hold-push` (`research/hold-push/README.md`).

- [x] **E5. Ruta con borde de color, sin tapar la congestión** · ✅ **Mario** (agente) · PR #53 (también anima la base con los tiempos reales por cuadra, `edge_times`). La ruta de la emergencia se dibuja con una línea blanca que cubre el color de ocupación de la avenida; pasa a un borde de color a los lados (`app/src/map/MapView.jsx`). **Criterio:** con la avenida congestionada se ve el rojo de la calle bajo la ruta.

- [x] **E6. Script para precalentar la caché del agente** · ✅ **Mario** (agente) · PR #54 (pendiente menor: avisar que deja la simulación en pausa y capturar errores por viaje). `scripts/precalentar_agente.py`: reinicia y pausa la simulación y mide con `agente_ruteo` los viajes de los escenarios de un clic. **Criterio:** una segunda corrida sale de la caché (segundos).

- [x] **E7. Glow simple de la ruta con la paleta del sitio** · ✅ **Mario** (agente) · PR #56 (pendiente menor: la capa `resalte` comparte color con el glow). El borde celeste de la ruta (E5) se ve feo: pasa a un glow suave de color de la paleta (`--sodio`), sin tapar la congestión (`app/src/map/MapView.jsx`).

- [x] **E8. El cartel PROPUESTA dice «Verde anticipado inteligente»** · ✅ **Mario** (agente) · PR #57. Nombre de `anticipada_ruteo` en `app/src/data/useTrip.js`.

- [x] **E9. El escenario de Bomberos Ñuñoa dice «verde anticipado inteligente»** · ✅ **Mario** (agente) · PR #58. Texto de `app/src/data/scenarios.js:49`.

### D. Integración (todos, 08:00–08:30)
- [ ] **D1. Batería de casos borde** (`tests/test_casos_borde.py`): A1, A2, B1 y B2 juntos, en la red real y en el recorte (`data/demo`). Se agregan al barrido como columnas "con 2 emergencias" y "con ETA ±20 s".
- [ ] **D2. Prueba de punta a punta de la demo** (checklist manual: mapa en vivo, despacho, comparación, casos borde con un clic). Cierra los **Hitos A, B y C**. · 🔒 **Marcelo** · parte automática ✅ (21/21, PR #42, `docs/prueba-demo.md`); falta el checklist manual de Marcelo para cerrar los Hitos A, B y C

## Fase 4c: Funcionalidades nuevas (04:30–10:30)
Especificación completa, contratos de API y criterios de aceptación en **[`docs/handoff-funcionalidades.md`](docs/handoff-funcionalidades.md)**. Si falta tiempo se corta en este orden: F2 → F1 → F4.
- [x] **F4. Contador de impacto de la sesión** (solo frontend; usa `baseResult` de la vista comparativa) *(sugerido: Conso)* · ✅ **Marcelo** · 04:46 · PR #46
- [x] **F1-back. Isócronas: `GET /coverage`** (Dijkstra con `dynamic_cost` vs. costo con prioridad) · ✅ **Mario** (agente) · 04:45 · PR #47
- [x] **F1-front. Isócronas: capa de cobertura + tarjeta "% de la red en 4 min"** *(sugerido: Marcelo)* · ✅ **Marcelo** · 05:21 · PR #50
- [x] **F2-back. Turno de llamadas SAMU: `/calls/start`, `/calls/stop`, `/calls/stats`** + decisión 0025 (umbral) *(sugerido: Mario)* · ✅ **Marcelo** · 05:35 · PR #48
- [x] **F2-front. Panel "Turno SAMU"** (iniciar/detener, indicadores con vs. sin prioridad, últimas llamadas) *(sugerido: Conso)* · ✅ **Marcelo** · 05:35 · PR #48
- [x] **G1. Botón "Limpiar simulación"** (front: cancela el caso, vacía viaje y flota y reinicia el motor) · ✅ **Mario** (agente) · 06:37 · PR #51
- [x] **G2. La referencia de la demo es la ruta con tráfico (`ruteo`, tipo Waze)** + decisión 0026 · ✅ **Mario** (agente) · 06:37 · PR #51
- [x] **G3. La emergencia con la prioridad pasa al frente de la fila de su acceso** (motor) + decisión 0027 · ✅ **Mario** (agente) · 06:37 · PR #52
- [x] **G4. Inversión de prioridad entre dos ambulancias** (el cruce lo tiene quien pidió primero, no quien llega antes; ajusta la decisión 0022) · ✅ **Mario** (agente) · 07:10 · PR #55
- [x] **G5. Rehacer el escenario "Dos ambulancias se cruzan"** (desfase que fuerce el conflicto: la de Pedro de Valdivia sale ~14 s antes) · ✅ **Mario** (agente) · 07:35 · PR #61
- [x] **G6. Regenerar las cifras de la ficha con el motor nuevo** (`anticipada_ruteo`, referencia `ruteo`, desglose ruteo vs semáforo) · ✅ **Mario** (agente) · 07:25 · PR #60
- [x] **G7. Corregir "¿se traslada la fila?" de docs/cifras.md** (comparar contra `ruteo`, citar el +13,8 de saturación, redondeo) · ✅ **Mario** (agente) · 07:50 · PR #62

## Fase 5: Pulido de la demo (09:00–11:00)
- [x] Quitar el trazo de color de la ruta de cada emergencia de la flota en el mapa (`flota-rutas` en `app/src/map/MapView.jsx`) · ✅ **Mario** (agente) · PR #72
- [x] Casos de la `anticipada` disponibles en el front como casos con un clic (control, fila en la ruta, ambulancia atrapada) con la demanda de cada uno · ✅ **Mario** (agente) · PR #70
- [x] Quitar la franja "Tiempo devuelto a emergencias" (ImpactBar, F4) de la pantalla al despachar una emergencia · ✅ **Conso** (agente) · 07:03 · PR #59
- [x] El cartel de la calle (tooltip) desaparece al quitar el mouse, arrastrar o hacer zoom; ya no se queda pegado en la última calle · ✅ **Conso** (agente) · 07:03 · PR #63
- [x] Recorte de la demo: Irarrázaval entre Campos de Deportes y Suecia, con un semáforo por cruce (nodos a < 35 m agrupados en un solo controlador sincronizado) → `data/demo/` · ✅ **Conso** (agente) · 00:21 · PR #22
- [x] Calles como flujo animado (partículas que avanzan según la ocupación, estilo simulación de fluidos) en vez de líneas planas (`app/`) · ✅ **Marcelo** · 01:33 · PR #30
- [x] Velocidades lentas (0,25× / 0,5×) y sirena roja/azul que sigue a la ambulancia o al carro de bomberos en el mapa (`app/`) · ✅ **Conso** (agente) · 00:21 · PR #22
- [x] Despacho sin API (respaldo): ruta real sobre el recorte, recorrido animado con sirena y estimación de demora en el navegador (`app/`) · ✅ **Conso** (agente) · 00:39 · PR #24
- [x] Flujo sin reinicios: partículas persistentes (las cometas no saltan cuando cambia la congestión), ocupación suavizada y sin redibujar en pausa · ✅ **Marcelo** · 02:10 · PR #33
- [x] Con varias emergencias, al terminar una las otras saltan a posiciones al azar (las transiciones de deck.gl interpolan por índice, no por id) · ✅ **Marcelo** (agente) · 07:32 · PR #64
- [x] Quitar el selector Ambulancia/Bomberos del despacho (no cambia nada en el motor); los escenarios siguen usando bomberos por dentro · ✅ **Marcelo** (agente) · 07:29 · PR #65
- [x] Turno SAMU más claro: solo ambulancias desde el Hospital de Carabineros (único hospital del área), ida al lugar de la emergencia y vuelta al hospital con prioridad, con la base y el lugar marcados en el mapa · ✅ **Marcelo** (agente) · 07:42 · PR #68
- [x] La ruta de color de cada emergencia tapa el flujo vehicular: dibujarla debajo de las partículas (`app/src/map/MapView.jsx`) · ✅ **Mario** (agente) · PR #66
- [ ] Vista alternativa de mapa de calor difuso (`HeatmapLayer`, con más peso a los autos lentos) y vista de puntos, con interruptor
- [x] `make demo` (o un script único) que levanta la API y el frontend desde cero; README actualizado · ✅ **Marcelo** · 22:09 · PR #16
- [ ] Mejoras de `make demo` (observaciones del critic de la #16): detectar el Python de la Microsoft Store en `demo.ps1`, `demo.sh` ejecutable, cierre que solo mata los procesos propios · 🔒 **Marcelo** (agente) · desde 22:20 · rama `marcelo/demo-mejoras`
- [x] Fluidez de la demo: movimiento suave de vehículos (sin frenazos ni saltos en la fila), red precalentada al iniciar (no arranca vacía), reinicio que espera a las emergencias y `make demo-recorte` · ✅ **Marcelo** · 00:53 · PR #26
- [x] Interfaz más clara y lenguaje profesional: textos que expliquen qué pasa en pantalla, sin jerga interna ("Sandbox", "En vivo · motor", "mock", "API") · ✅ **Marcelo** (agente) · 10:47 · PR #76
- [ ] Escenarios precalculados de respaldo (decisión 0006), con un modo de la UI que los reproduce sin backend en vivo
- [ ] Probar en un computador limpio
- [ ] *(Opcional, solo si el Hito C está listo, ver decisión 0021)* Velum Labs (Inkling 2 Mini): explicación automática de los resultados o preguntas tipo "¿qué pasa si sube la demanda 30 %?"

## Fase 6: Ficha, pitch y publicación (10:00–12:00)
- [ ] Ficha breve de 1 página: problema, área, método (simulador propio + Webster + OSM), resultados por estrategia, costos, permisos e incentivos → `docs/ficha.md`
- [x] Pitch de 2–3 min alineado con la rúbrica (impacto, originalidad, funciona end-to-end, complejidad técnica) + versión de 60 s para los jueces en la mesa · ✅ **Conso** (agente) · 10:47 · PR #78 · versión de 4 min en `pitch/pitch.md`
- [x] Pitch de 3 min (`pitch/pitch-3min.md`) y sacar la línea del equipo del de 4 min · ✅ **Conso** (agente) · 11:13 · PR #83
- [x] Pitch de 4 y 3 min: el agente que gestiona los semáforos, sin tecnicismos, y la presentación (`pitch/presentacion.pptx`) con la paleta de la app, consistente con el guion · ✅ **Marcelo** (agente) · 11:41 · PR #86 (mergeada sin critic, por decisión de Marcelo)
- [x] Slide 6 y sección del agente: el agente gestiona y se reajusta según cómo reacciona el tráfico (sin «abre el verde justo antes»); slides 3 y 8 con captura nueva · ✅ **Marcelo** (agente) · 11:53 · PR #87
- [x] Presentación: imágenes nuevas de Marcelo en las slides 3 y 8 · ✅ **Marcelo** (agente) · 11:59 · PR #88 (sin critic, por decisión de Marcelo)
- [x] Pitch y presentación con las cifras de `vaciado_adaptativo` (0029); la demo pasa a «filas en la ruta» · ✅ **Marcelo** (agente) · 12:33 · PR #89 (sin critic, por decisión de Marcelo)
- [x] El proyecto se llama **ClearCancha** (app, API, README, guiones y presentación) · ✅ **Marcelo** (agente) · 12:39 · PR #90 (sin critic, por decisión de Marcelo)
- [ ] Post público con video o GIF de la demo
- [x] Hoja de resultados de la `anticipada` (HTML) para tener a mano en el pitch → `docs/pitch-anticipada.html` · ✅ **Mario** (agente) · 08:55 · PR #71
- [x] Corregir `research/mecanismo-anticipada.md` (liberación de salidas, `_promote`, traspaso a la siguiente en espera, verde soltado antes de que llegue la ambulancia) · ✅ **Mario** (agente) · 07:35 · PR #67
- [x] Casos de prueba que muestran los beneficios de la `anticipada` (fila en la ruta, salida llena, ruta obligada, control sin fila, costo en transversales, límite) → `tests/test_anticipada_casos.py` y `research/anticipada-casos.md` · ✅ **Mario** (agente) · PR #69

- [x] Base realista: la emergencia cruza en rojo tras una pausa (estrategia `base_rojo`, `SUPUESTO`) y la comparación pasa a medirse contra ella → decisión 0028, `sim/engine.py`, `sim/emergency.py`, `research/` · ✅ **Mario** (agente) · PR #73

- [x] Ganancia de la `anticipada` según la pausa de cruce en rojo (4, 8 y 15 s) en `docs/cifras.md` y en la hoja del pitch · ✅ **Mario** (agente) · PR #74

- [x] Caso de congestión fuerte (150 %) como sección propia en la hoja del pitch, con las cuatro referencias y su costo · ✅ **Mario** (agente) · PR #75

- [x] La referencia de la demo (API y front) pasa a `base_rojo` · ✅ **Mario** (agente) · PR #81

- [x] Corregir las cifras del pitch: la ganancia se mide en tiempo total de viaje (T_real), no solo en demora → `docs/cifras.md`, `docs/pitch-anticipada.html`, decisión 0028, `research/ganancia-por-pausa.csv` · ✅ **Mario** (agente) · PR #77
- [x] Calibrar el A* de la `anticipada` (medido y desactivado); `base_rojo` pasa a la ruta A*; API y front comparan contra `base_rojo`; cifras regeneradas · ✅ **Mario** (agente) · PR #81
- [x] La propuesta pasa de `anticipada_ruteo` a `vaciado_adaptativo` (mejor en las 3 demandas con semillas nuevas): cifras, pitch, API y front · ✅ **Mario** (agente) · PR #85 (referencia `base_rojo` = GPS A* sin espera de semáforo; −28,5 / −25,2 / −29,3 s)

## Fase 7: Buffer y ensayo (12:00–13:00)
- [ ] Congelar `main` y crear el tag `v1-demo`
- [ ] Grabar el video de respaldo de la demo
- [ ] Ensayar el pitch 2 veces con cronómetro (los 3)

---

## Frentes de trabajo (sin dueños fijos)

Sirven de referencia para elegir qué reclamar y saber qué afecta a quién. Si trabajas en un frente que otra persona está tocando, coordínate con ella.

| Frente | Carpetas | Entrega a los demás |
|---|---|---|
| Datos y red | `data/`, `research/` | `network.geojson`, `signals.json`, `demand.csv` |
| Motor de simulación | `sim/` | Frames, `trip_result` y estrategias |
| API | `api/` | Endpoints y WebSocket (contrato 0006) |
| Frontend | `app/` | Mapa, controles, panel y vista comparativa |
| Relato | `docs/` | Ficha, pitch, video y post |

**Puntos de integración** (los tres se juntan 10 min): el **Hito A** (~03:30), el **Hito B** (~06:30) y el **Hito C** (~09:00).

## Riesgos y mitigación
| Riesgo | Mitigación |
|---|---|
| El área elegida tiene pocos semáforos o pares en OSM | Comparar las 3 áreas en la Fase 1 y completar a mano los cruces principales, marcados como `SUPUESTO` |
| La UOCT no responde a tiempo | Los tiempos de Webster son el plan principal; la UOCT es un bonus |
| El motor queda lento con muchos autos | Radio chico (~1 km), eventos discretos (no por paso de tiempo) y frames cada N segundos simulados |
| El motor no está listo para el Hito A | El frontend sigue con el mock; recortar ceda el paso antes que spillback |
| No alcanzan las 4 estrategias | Orden fijo: base → prioridad → ruteo → ola verde; se corta desde el final |
| La demo falla en vivo | Escenarios precalculados y video de respaldo |
| Conflictos de merge | Claims en este archivo, PRs chicos y contrato 0006 fijo |
