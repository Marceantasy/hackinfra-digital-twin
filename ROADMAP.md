# ROADMAP: Digital Twins para la movilidad urbana (20 h)

> **Pregunta del track:** ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.
>
> **Entregable:** demo reproducible (actual vs. propuesta, misma demanda, métricas de demora, colas y viajes) + ficha breve + pitch.

Las horas son relativas al inicio (H0). **Este archivo es el tablero de tareas:** antes de trabajar en una tarea, hay que reclamarla (🔒) y luego reportar su estado según el flujo de *Claim y reporte de tareas* en `AGENTS.md`. Ejemplo: `- [ ] Tarea · 🔒 **Mario** · desde 14:20 · rama `mario/mapa``

| Fase | Horas | Objetivo | Hito de salida |
|---|---|---|---|
| 0. Setup | H0–H1 | Repo, accesos, keys y entorno | Los 3 pueden hacer push y tienen `.env` |
| **1. Investigación del problema** | **H1–H4** | Entender el problema y elegir el caso | Decisión 0002 (caso) y 0003 (herramienta) |
| 2. Diseño | H4–H5 | Arquitectura, contrato de datos y alternativas a probar | Decisión 0004 (stack y contrato) |
| 3. Gemelo base | H5–H10 | Escenario actual simulado y razonablemente calibrado | Baseline corre con un comando |
| 4. Escenarios y métricas | H10–H14 | Propuesta(s) con la misma demanda y comparación | Tabla comparativa de métricas |
| 5. Demo y visualización | H14–H17 | Demo visual reproducible | Demo end-to-end en `main` |
| 6. Ficha, pitch y publicación | H17–H19 | Ficha breve, pitch y post público | Ficha en `docs/` y post publicado |
| 7. Buffer y ensayo | H19–H20 | Ensayar el pitch, congelar `main` y tener respaldo | Video de respaldo de la demo |

---

## Fase 0: Setup (H0–H1)
- [ ] Todos aceptan la invitación al repo y lo clonan
- [ ] Cada uno crea su `.env` desde `.env.example` (keys por el chat privado)
- [ ] Leer `AGENTS.md` y `decisions/`
- [ ] Acordar el canal de comunicación y la hora de los check-ins

## Fase 1: Investigación del problema (H1–H4) 🔍
**Objetivo:** llegar con evidencia a la decisión del caso y de la herramienta. No se escribe código del producto todavía, salvo pruebas rápidas de herramientas.

**Problema y caso** (Consu lidera; aportan todos)
- [ ] ¿Qué es el "efecto traslado" del taco (demanda inducida, rutas alternativas)? ¿Cómo se mide?
- [ ] Candidatos a caso: un cruce, un corredor o un acceso. Incluye evaluar **El Cortijo / acceso desde Vespucio Norte** (opcional, pero alinea con el sponsor)
- [ ] Para cada candidato: ¿hay datos?, ¿se puede modelar en pocas horas?, ¿tiene impacto visible?
- [ ] Intervenciones posibles: programación de semáforos, pistas reversibles o exclusivas, ramp metering, rediseño del acceso, tarificación o incentivos, cambios de horario
- [ ] Terreno: costos aproximados, permisos (MOP, municipios, SEREMITT, UOCT) e incentivos o contrato de la concesión (Vespucio Norte)

**Datos** (Consu + Mario)
- [ ] Red vial: OpenStreetMap (osmnx / netconvert)
- [ ] Demanda y conteos: datos públicos del MTT/UOCT/SECTRA, GTFS de Red (DTPM), velocidades de Waze/Google si están disponibles; si no hay, `SUPUESTO` documentado
- [ ] Revisar qué aporta la API de Croma (`CROMA_API_KEY`) y otros recursos de los sponsors

**Herramienta de simulación** (Marcelo lidera)
- [ ] Spike de 30–45 min en cada candidata: **SUMO** (microscópico, estándar, TraCI), **UXsim** (Python, mesoscópico, rápido de montar) y CityFlow
- [ ] Criterios: tiempo hasta el primer resultado, métricas que entrega (demora, colas, viajes completados/pendientes) y facilidad para visualizar

**Salida de la fase:** `research/` con notas y fuentes, más las decisiones **0002 (caso + intervención)** y **0003 (herramienta de simulación)**.

## Fase 2: Diseño (H4–H5)
- [ ] Definir 1 escenario actual + 1–2 propuestas (máximo 3 en total)
- [ ] Contrato de salida: JSON/CSV por escenario con `delay_mean`, `queue_max/mean` por tramo, `trips_completed`, `trips_pending` y métricas en **calles aledañas** (para detectar el traslado)
- [ ] Stack de la demo (por ejemplo, Python + Streamlit/Deck.gl o web estática con los resultados)
- [ ] Decisión 0004 (stack y contrato)

## Fase 3: Gemelo base (H5–H10)
- [ ] Red del caso importada y limpia (Marcelo)
- [ ] Demanda base (OD o flujos) con la misma semilla y reproducible (Marcelo + Consu)
- [ ] Calibración gruesa contra los datos disponibles (Consu)
- [ ] Esqueleto de la demo leyendo el contrato con datos mock (Mario)
- [ ] `make run` / script único que corre el baseline

## Fase 4: Escenarios y métricas (H10–H14)
- [ ] Implementar la(s) propuesta(s) **con exactamente la misma demanda**
- [ ] Varias semillas, para que no sea suerte
- [ ] Tabla comparativa: demora, colas y viajes completados/pendientes, en el corredor **y en las calles aledañas**
- [ ] Respuesta explícita: ¿alivia el nudo o traslada la fila?

## Fase 5: Demo y visualización (H14–H17)
- [ ] Mapa o animación del actual vs. la propuesta lado a lado (Mario)
- [ ] Panel de métricas (Mario + Marcelo)
- [ ] README con instrucciones para reproducir desde cero
- [ ] Probar la demo en un computador limpio

## Fase 6: Ficha, pitch y publicación (H17–H19)
- [ ] Ficha breve de 1 página: problema, caso, intervención, resultados, costos, permisos e incentivos (Consu)
- [ ] Pitch de 2–3 min centrado en la rúbrica: impacto, originalidad, funciona end-to-end y complejidad técnica (Mario)
- [ ] Post público con video o capturas (todos)

## Fase 7: Buffer y ensayo (H19–H20)
- [ ] Congelar `main` y crear el tag `v1-demo`
- [ ] Grabar un video de respaldo de la demo
- [ ] Ensayar el pitch 2 veces con cronómetro, incluyendo la versión corta para jueces en la mesa

---

## Riesgos y mitigación
| Riesgo | Mitigación |
|---|---|
| No hay datos reales de demanda | Supuestos documentados y análisis de sensibilidad (±20 % de demanda) |
| La herramienta de simulación toma demasiado tiempo | Timebox del spike; plan B con UXsim (Python puro) |
| La demo falla en vivo | Video de respaldo y resultados precalculados |
| Conflictos de merge | Carpetas por persona, PRs chicos y contrato de datos fijo |
