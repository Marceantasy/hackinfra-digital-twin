# AGENTS.md: cómo trabajamos

Instrucciones para humanos y agentes de IA (Claude Code, Codex, Cursor, etc.) que trabajen en este repo.
**Léelo entero antes de tocar código.**

## Contexto

- **Evento:** Hack Infra Futuro 2026 (https://hackinfrafuturo.cl). En total son 20 horas; **el cierre es a las 13:00 del dom 6 dic** y los horarios están en `ROADMAP.md`.
- **Track 02:** *Digital Twins para la movilidad urbana*, de Patagónica.
  > ¿Cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.
- **Qué pide el track:**
  1. **Elige tu caso:** modela un cruce, un corredor o un acceso.
  2. **Compara alternativas:** escenario actual vs. propuesta, **con la misma demanda**.
  3. **Mide el efecto:** demora, filas (colas) y viajes completados o pendientes.
  4. **Muestra la demo:** una demo **reproducible** y una **ficha breve**.
  5. **Piensa en terreno:** costos, permisos e incentivos de la concesión.
  6. **El Cortijo (opcional):** ¿el acceso desde Vespucio Norte alivia el nudo o traslada la fila?
- **Nuestro proyecto:** [`sandbox_simulador_trafico.md`](sandbox_simulador_trafico.md). Es un sandbox de tráfico de Santiago con la red real de OSM, un **simulador propio mesoscópico de eventos discretos** (no SUMO), vehículos de emergencia (ambulancias y bomberos) con medición de demora, 4 estrategias comparadas sobre el mismo tráfico (base, prioridad semafórica, ruteo inteligente y ola verde) y la congestión como mapa de calor. El plan está en `ROADMAP.md` y las decisiones en `decisions/`.
- **Rúbrica:** impacto en la vida de las personas · originalidad (¿novedoso o copia?) · **flujo principal funcionando de punta a punta** (no solo promesas en slides) · complejidad técnica (¿sistema real o capa superficial?).
- **Evaluación el domingo:** en la Fase 1, 1 o 2 jueces pasan por la mesa a ver pitch y demo en vivo, comparándonos con el equipo siguiente (formato torneo). En la Fase 2, los mejores del ranking hacen pitch en vivo ante todo el panel, que puntúa con la rúbrica.
- **Publícalo online:** hay que dejar evidencia pública de lo construido en alguna red social.

## Equipo (trabajamos los tres **en paralelo**)

| Persona | GitHub |
|---|---|
| **Marcelo** | `Marceantasy` |
| **Conso** | `Consolo0` |
| **Mario** | `mariopedemonte12` |

**No hay roles fijos** (decisión 0009): cada uno toma la siguiente tarea libre del `ROADMAP.md` según lo que vaya surgiendo, de preferencia de la ruta crítica, y la reclama (🔒).

Para un agente de IA: pregunta con quién estás trabajando (Marcelo, Conso o Mario) y reclama las tareas a su nombre. Si vas a tocar un frente donde otra persona tiene una tarea reclamada, avísale antes.

## Reglas de trabajo en paralelo

1. **`main` siempre funciona.** Nadie hace push directo a `main` con cambios que rompan la demo.
2. **Un worktree y una rama por tarea o feature** (ver "Worktrees" más abajo). Las ramas son cortas y se llaman `<persona>/<tema>`, por ejemplo `marcelo/sim-baseline`, `conso/datos-conteos` o `mario/mapa-colas`.
3. **PRs pequeños y frecuentes** (idealmente cada 1–2 h). **No se requiere revisión humana, pero sí la del agente critic** (ver "Critic" más abajo): quien abre el PR lo mergea con *squash* cuando los tests pasen (`pytest -q`), su rama esté al día con `main` y el critic apruebe. Si el cambio toca el contrato (0006) o una decisión aceptada, avisa a los demás antes de mergear.
4. **Sincroniza constantemente** (ver "Revisar el estado del repo" más abajo).
5. **Carpetas por frente** (sin dueños fijos; el claim indica quién está trabajando en qué):
   - `sim/`: motor del simulador (eventos discretos, reglas, ruteo, estrategias)
   - `api/`: API FastAPI + WebSocket
   - `data/` y `research/`: extracción OSM, semáforos, demanda e investigación
   - `app/`: frontend Vite + React + deck.gl
   - `docs/`: ficha y pitch
6. **Contrato entre áreas:** `decisions/0006-stack-y-contrato.md` define `network.geojson`, `signals.json`, `demand.csv`, los frames de simulación, `trip_result` y la API. No se cambia sin avisar a los tres. Mientras falte la pieza de otro, se trabaja con los mocks de `data/mock/`.
7. **Check-ins cada 2 h** (5 min): qué hice, qué sigue, qué me bloquea. Al terminar, se actualiza `ROADMAP.md`.
8. **Si te bloqueas más de 30 min, pide ayuda.**

## Worktrees: un worktree por tarea 🌳

**Cada tarea o feature se trabaja en su propio worktree, con su propia rama** (decisión 0013). La carpeta del clon se queda siempre en `main` y solo se usa para sincronizar, hacer claims y crear o borrar worktrees; ahí no se programa.

Los worktrees van fuera del repo, en `../hackinfra-worktrees/<tema>`.

**Crear** (desde la carpeta del clon, después del claim):
```bash
git pull --rebase origin main
git worktree add -b <persona>/<tema> ../hackinfra-worktrees/<tema> main
cd ../hackinfra-worktrees/<tema>
cp STATE.template.md STATE.md         # y complétalo antes de escribir código
ln -s "$(git worktree list --porcelain | sed -n '1s/^worktree //p')/.env" .env   # si usas keys
```

- Lo que está en `.gitignore` (`.env`, `.venv/`, `node_modules/`, `data/raw/`) **no se copia** al worktree nuevo: enlázalo o instálalo de nuevo.
- Si levantas la API o el frontend en dos worktrees a la vez, usa puertos distintos.
- **Un agente trabaja en un solo worktree**, el de su tarea. No edita, no hace commit y no cambia de rama en el de otro.

## `STATE.md`: el estado de cada worktree 📋

Cada worktree tiene un `STATE.md` en su raíz, copiado de [`STATE.template.md`](STATE.template.md). Es **la única ventana** que tienen los demás a ese trabajo, así que tiene que bastar por sí solo.

**Mantenerlo (en tu worktree):**
- Actualízalo al empezar, al terminar cada paso relevante, al cambiar de plan, al bloquearte, antes de pausar y antes de cada push.
- Que sea corto (menos de 40 líneas): estado actual, no una bitácora. Reescribe, no acumules.
- Haz commit de `STATE.md` en tu rama y súbelo, al menos en cada check-in: así lo ven los que están en otro computador.
- Nunca pongas secretos.

**Antes de mergear, sácalo de la rama** para que nunca llegue a `main` (si llega, choca con el de todos los demás):
```bash
git rm STATE.md && git commit -m "quita STATE.md antes del merge" && git push
```

**Revisar a los demás (OBLIGATORIO):** mira de forma general todos los worktrees en los mismos momentos que revisas el repo (ver más abajo):
```bash
git fetch --all --prune
# worktrees de este computador (incluye cambios sin commitear)
git worktree list --porcelain | sed -n 's/^worktree //p' | while read -r d; do
  [ -f "$d/STATE.md" ] && { echo "=== $d"; cat "$d/STATE.md"; }
done
# ramas subidas, de los tres
git for-each-ref --format='%(refname:short)' refs/remotes/origin | while read -r r; do
  s=$(git show "$r:STATE.md" 2>/dev/null) && printf '=== %s\n%s\n' "$r" "$s"
done
```
Si una rama sale en las dos listas, vale la local (es más reciente).

**Regla para agentes: el trabajo en curso de otro worktree se conoce SOLO a través de su `STATE.md`.**
- No leas sus archivos, diffs ni commits (ni por la ruta del worktree ni con `git show` o `git diff` sobre su rama).
- Sí puedes ver qué worktrees, ramas y PRs existen, y leer todo lo que ya está mergeado en `main`.
- Si su `STATE.md` falta, está desactualizado o no responde tu duda, **no investigues por tu cuenta**: dile a tu humano que le pregunte a esa persona.
- Si su `STATE.md` muestra que toca los mismos archivos o una interfaz que usas, avisa a tu humano antes de seguir.

**Cerrar** (tras el merge, desde la carpeta del clon):
```bash
git pull --rebase origin main
git worktree remove ../hackinfra-worktrees/<tema>
git branch -D <persona>/<tema>
git push origin --delete <persona>/<tema>   # no, si otro PR depende de esta rama
```
Usa `gh pr merge --squash` sin `--delete-branch`, que falla desde un worktree porque `main` ya está abierto en la carpeta del clon.

## Critic: revisión antes de mergear 🔍

**Ninguna PR se mergea sin el `VEREDICTO: APRUEBA` del agente critic** (decisión 0014). Sus criterios y formato están en [`.claude/agents/critic.md`](.claude/agents/critic.md).

1. Abre la PR, con la rama al día con `main`, los tests pasando y `STATE.md` ya sacado.
2. Lanza el critic como **subagente nuevo**, sin el contexto de quien escribió el código, y dale solo el número de la PR. **Usa un modelo potente, sea del proveedor que sea:** el más capaz que tenga tu herramienta, nunca uno pequeño o rápido. En Claude Code es el subagente `critic` (ya fija `opus`); en otras herramientas, abre una sesión o agente aparte con ese archivo como instrucciones y elige ahí el modelo.
3. Publica su respuesta tal cual en la PR: `gh pr comment <n> --body "..."`.
4. Si dice `BLOQUEA`, corrige, sube y vuelve a pasar el critic. Si crees que se equivoca, decide tu humano, no el agente.
5. Cualquier commit posterior a la aprobación exige revisar de nuevo.

## Revisar el estado del repo (OBLIGATORIO) 🔄

Hay tres personas y sus agentes trabajando al mismo tiempo, así que **el repo cambia mientras trabajas**. Antes de actuar, asume que tu copia local está desactualizada.

Revisa el estado del repo en estos momentos:
- **Al empezar una sesión o una tarea nueva**
- **Antes de hacer claim de una tarea**
- **Antes de cada commit y de cada push**
- **Al menos cada 30 minutos** mientras trabajas, o después de cualquier paso largo

Comandos:
```bash
git fetch --all --prune
git status                          # ¿estás atrasado o adelantado respecto a origin?
git log --oneline HEAD..origin/main # qué subieron los demás desde tu último pull
git pull --rebase origin main       # traer cambios (en tu rama: git rebase origin/main)
gh pr list                          # PRs abiertos: qué está haciendo cada uno
```
Además, revisa los `STATE.md` de todos los worktrees (comandos en la sección `STATE.md`).

Si alguien cambió algo que afecta tu tarea (el contrato de datos, una decisión nueva en `decisions/`, archivos que estás tocando), **detente, lee esos cambios y ajústate** antes de seguir. No sobrescribas el trabajo de otra persona. Si hay un conflicto que no entiendes, pregúntale a quien hizo el cambio.

## Claim y reporte de tareas 🙋

**Nadie trabaja en una tarea sin haberla reclamado antes.** Así evitamos que dos personas hagan lo mismo y todos saben qué está pasando.

El tablero es `ROADMAP.md`. Cada tarea tiene un estado:

| Estado | Formato en `ROADMAP.md` |
|---|---|
| Libre | `- [ ] Tarea` |
| En curso (claim) | `- [ ] Tarea · 🔒 **Conso** · desde HH:MM · rama `conso/tema`` |
| Bloqueada | `- [ ] Tarea · ⛔ **Conso** · bloqueada: motivo` |
| Terminada | `- [x] Tarea · ✅ **Conso** · HH:MM · PR #N` |

**Flujo:**
1. **Sincroniza** (`git pull --rebase origin main`) y revisa que nadie haya reclamado ya la tarea.
2. **Reclámala:** desde la carpeta del clon (en `main`), edita la línea en `ROADMAP.md`, haz commit con el mensaje `claim: <tarea> (<persona>)` y **súbelo de inmediato a `main`**. Este tipo de commit (solo `ROADMAP.md`) es la única excepción a la regla de PRs. Si el push falla porque alguien subió algo antes, haz pull, vuelve a revisar y reintenta.
   Después del claim, crea el worktree de la tarea (ver "Worktrees").
3. **Reporta avances:** al hacer check-in o cuando haya un cambio relevante (avance importante, cambio de alcance, bloqueo), actualiza la línea con commit `status: ...`.
4. **Cierra la tarea:** apenas mergees tu PR, márcala como terminada (`- [x]` con el número del PR) en un commit `done: <tarea>`.
5. **Libera la tarea** si la abandonas o cambias de prioridad: borra el 🔒 con un commit `release: <tarea>` para que otra persona la pueda tomar.
6. Si aparece una tarea que no está en el roadmap, **agrégala primero** a la fase que corresponda y luego reclámala.

Para un agente de IA: haz claim en nombre de la persona con la que trabajas (por ejemplo, `🔒 **Mario** (agente)`). Nunca tomes una tarea que tenga el 🔒 de otra persona. Al terminar tu sesión, deja el estado actualizado y avisa a tu humano qué reportaste.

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
  - `VELUM_API_KEY`: API de Velum Labs (modelo `inkling-2-mini`, ver abajo).

### APIs disponibles

| API | Qué tenemos | Cómo se usa |
|---|---|---|
| **Croma** | API key | `CROMA_API_KEY` en `.env` |
| **Velum Labs** | Créditos del evento (`inkling-2-mini`) | Key en `platform.hackinfrafuturo.cl` (Cupones), guardarla como `VELUM_API_KEY` en `.env`. Endpoint: `https://inkling.velum.sh/v1` (OpenAI-compatible). Auth: `Authorization: Bearer <VELUM_API_KEY>`. Contexto 1M tokens, salida máx. 16384 tokens |

Si aparecen más créditos o APIs de los sponsors, agrégalos a esta tabla (la key va en `.env`, nunca aquí).
- **En el código:** se leen desde el entorno (`os.environ["CROMA_API_KEY"]` / `process.env.CROMA_API_KEY`, con `python-dotenv` o `dotenv`). Nunca se escriben en el código.
- **Agentes de IA:** no impriman, copien ni hagan commit del contenido de `.env`. Antes de cada commit, revisen que no se cuele ningún secreto (`git diff --staged`).
- Si una key se filtra, hay que rotarla de inmediato y avisar al equipo.

## Definición de "terminado" para la demo

- [ ] Hay un comando documentado en el README que levanta la demo desde cero (**reproducible**).
- [ ] Muestra la red real con semáforos y pares, más un slider de demanda y la congestión como calles coloreadas o heatmap.
- [ ] Permite elegir el tipo de emergencia (ambulancia o bomberos), el origen y el destino con clics, y reporta `T_libre`, `T_real`, demora, detenciones y tramo más lento.
- [ ] Compara las estrategias (base vs. prioridad) sobre **el mismo estado de tráfico** e indica **si la congestión se traslada a otra calle**.
- [ ] La ficha breve (1 página) está en `docs/`.
- [ ] Hay evidencia pública publicada.

## Estilo

- Documentación y commits en español. Para los commits usamos mensajes cortos e imperativos (`agrega escenario con pista exclusiva`).
- Todo supuesto del modelo (demanda, tiempos de semáforo, capacidades) va con su fuente o queda marcado como `SUPUESTO`.
