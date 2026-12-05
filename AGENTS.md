# AGENTS.md: cómo trabajamos

Instrucciones para humanos y agentes de IA (Claude Code, Codex, Cursor, etc.) que trabajen en este repo.
**Léelo entero antes de tocar código.**

## Contexto

- **Evento:** Hack Infra Futuro 2026 (https://hackinfrafuturo.cl). Hay **20 horas** para construir el proyecto.
- **Track 02:** *Digital Twins para la movilidad urbana*, de Patagónica.
  > ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.
- **Qué pide el track:**
  1. **Elige tu caso:** modela un cruce, un corredor o un acceso.
  2. **Compara alternativas:** escenario actual vs. propuesta, **con la misma demanda**.
  3. **Mide el efecto:** demora, filas (colas) y viajes completados o pendientes.
  4. **Muestra la demo:** una demo **reproducible** y una **ficha breve**.
  5. **Piensa en terreno:** costos, permisos e incentivos de la concesión.
  6. **El Cortijo (opcional):** ¿el acceso desde Vespucio Norte alivia el nudo o traslada la fila?
- **Rúbrica:** impacto en la vida de las personas · originalidad (¿novedoso o copia?) · **flujo principal funcionando de punta a punta** (no solo promesas en slides) · complejidad técnica (¿sistema real o capa superficial?).
- **Evaluación el domingo:** en la Fase 1, 1 o 2 jueces pasan por la mesa a ver pitch y demo en vivo, comparándonos con el equipo siguiente (formato torneo). En la Fase 2, los mejores del ranking hacen pitch en vivo ante todo el panel, que puntúa con la rúbrica.
- **Publícalo online:** hay que dejar evidencia pública de lo construido en alguna red social.

## Equipo (trabajamos los tres **en paralelo**)

| Persona | GitHub | Foco inicial (se puede cambiar) |
|---|---|---|
| **Marcelo** | `Marceantasy` | Motor de simulación / backend del gemelo digital |
| **Consu** | `Consolo0` | Investigación del problema, datos, terreno (costos, permisos, concesión) y ficha |
| **Mario** | `mariopedemonte12` | Visualización, frontend de la demo y pitch |

Para un agente de IA: pregunta con quién estás trabajando (Marcelo, Consu o Mario) y respeta su área. Si vas a tocar el área de otra persona, avísale antes.

## Reglas de trabajo en paralelo

1. **`main` siempre funciona.** Nadie hace push directo a `main` con cambios que rompan la demo.
2. **Ramas cortas** con el nombre `<persona>/<tema>`, por ejemplo `marcelo/sim-baseline`, `consu/datos-conteos` o `mario/mapa-colas`.
3. **PRs pequeños y frecuentes** (idealmente cada 1–2 h). Otra persona del equipo los revisa rápido y se mergean con *squash*.
4. **Haz `git pull --rebase` seguido** para no acumular conflictos.
5. **Separación de carpetas** para no pisarnos (se ajustará cuando definamos el stack en `decisions/`):
   - `sim/`: modelo y escenarios (Marcelo)
   - `research/` y `data/`: investigación y datos (Consu)
   - `app/`: visualización y demo (Mario)
   - `docs/`: ficha breve y pitch (todos)
6. **Contratos entre áreas:** el formato de salida de la simulación (métricas por escenario: demora, largo de cola, viajes completados y pendientes) se define en una decisión y no se cambia sin avisar.
7. **Check-ins cada 2 h** (5 min): qué hice, qué sigue, qué me bloquea. Al terminar, se actualiza `ROADMAP.md`.
8. **Si te bloqueas más de 30 min, pide ayuda.**

## Decisiones (`decisions/`)

Toda decisión que cueste revertir (caso de estudio, herramienta de simulación, stack, fuentes de datos, supuestos de demanda, métricas, alcance) se registra en `decisions/`:

- Copia `decisions/0000-plantilla.md` a `decisions/NNNN-titulo-corto.md` con el siguiente número libre.
- Que sea breve: contexto, opciones, decisión, consecuencias.
- Agrégala al índice de `decisions/README.md`.
- Los agentes de IA deben **leer `decisions/` antes de proponer cambios de arquitectura** y no contradecir una decisión aceptada sin proponer una nueva que la reemplace.

## API keys y secretos 🔐

- **Dónde se guardan:** en un archivo **`.env` en la raíz del repo, solo en local**. Está en `.gitignore`, así que **nunca se sube a GitHub**.
- **Plantilla:** `.env.example` lista las variables necesarias, sin valores. Si agregas una variable nueva, agrégala también ahí.
- **Cómo compartirlas:** por el chat privado del equipo, nunca en commits, issues, PRs, código ni logs.
- **Variables actuales:**
  - `CROMA_API_KEY`: API de Croma.
- **En el código:** se leen desde el entorno (`os.environ["CROMA_API_KEY"]` / `process.env.CROMA_API_KEY`, con `python-dotenv` o `dotenv`). Nunca se escriben en el código.
- **Agentes de IA:** no impriman, copien ni hagan commit del contenido de `.env`. Antes de cada commit, revisen que no se cuele ningún secreto (`git diff --staged`).
- Si una key se filtra, hay que rotarla de inmediato y avisar al equipo.

## Definición de "terminado" para la demo

- [ ] Hay un comando documentado en el README que levanta la demo desde cero (**reproducible**).
- [ ] Muestra el escenario actual vs. la propuesta con la misma demanda.
- [ ] Reporta demora, colas y viajes completados/pendientes, e indica **si la congestión se traslada a otra calle**.
- [ ] La ficha breve (1 página) está en `docs/`.
- [ ] Hay evidencia pública publicada.

## Estilo

- Documentación y commits en español. Para los commits usamos mensajes cortos e imperativos (`agrega escenario con pista exclusiva`).
- Todo supuesto del modelo (demanda, tiempos de semáforo, capacidades) va con su fuente o queda marcado como `SUPUESTO`.
