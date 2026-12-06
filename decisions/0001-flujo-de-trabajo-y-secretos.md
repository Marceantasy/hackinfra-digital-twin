# 0001: Flujo de trabajo, repo y manejo de secretos

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** Marcelo, Conso, Mario

## Contexto
Somos 3 personas trabajando en paralelo durante 20 horas, con apoyo de agentes de IA. Necesitamos evitar conflictos y no filtrar API keys.

## Decisión
- Repo privado en GitHub, con `main` siempre funcional, ramas `<persona>/<tema>` y PRs chicos con squash merge.
- `AGENTS.md` es la fuente de verdad sobre cómo trabajar (`CLAUDE.md` lo importa).
- Los secretos van en `.env` local (en `.gitignore`), las variables se documentan en `.env.example` y las keys se comparten solo por el chat privado del equipo.
- Las decisiones costosas de revertir se registran en `decisions/`.

## Consecuencias
- Cada integrante debe crear su propio `.env`.
- Hay que revisar `git diff --staged` antes de cada commit.
