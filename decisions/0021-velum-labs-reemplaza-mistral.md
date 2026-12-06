# 0021: Uso de Velum Labs (Inkling 2 Mini) en reemplazo de Mistral

- **Fecha / hora:** 2026-12-06
- **Estado:** Aceptada (reemplaza a 0008)
- **Quién decide:** Marcelo / Consu / Mario

## Contexto
La decisión 0008 (uso opcional de Mistral AI) quedó aceptada, pero los créditos del evento disponibles para este equipo son de **Velum Labs** (modelo `inkling-2-mini`), no de Mistral. Se necesita un LLM para la tarea opcional del agente que regula los semáforos (Fase 4) y para la explicación automática de resultados (Fase 5).

## Opciones consideradas
1. **Mantener Mistral** y pedir créditos distintos: contras — no hay créditos de Mistral disponibles; pros — sin cambio.
2. **Reemplazar por Velum Labs** (`inkling-2-mini`): pros — créditos del evento ya disponibles; contras — nueva API (OpenAI-compatible, no Anthropic), requiere cliente propio.
3. **No usar LLM**: descartado — el agente de semáforos y la explicación automática dependen de un LLM.

## Decisión
Velum Labs (`inkling-2-mini`) reemplaza a Mistral AI. El key va en `.env` como `VELUM_API_KEY` (sin valores en el repo). El endpoint es `https://inkling.velum.sh/v1` (OpenAI-compatible: `POST /v1/responses` preferido, `POST /v1/chat/completions`, `GET /v1/models`). Auth: `Authorization: Bearer <VELUM_API_KEY>`. Contexto de 1M tokens (`1048576`) y salida máxima de 16384 tokens.

## Consecuencias
- La decisión 0008 queda **Reemplazada por 0021**.
- `.env.example` lista `VELUM_API_KEY` (no `MISTRAL_API_KEY`).
- `AGENTS.md` actualiza la tabla de APIs y las variables actuales.
- `ROADMAP.md` reemplaza "Mistral" por "Velum Labs (Inkling 2 Mini)" en las tareas opcionales.
- El código de la tarea `mario/agente-semaforos` (si se implementa) debe usar el cliente OpenAI-compatible contra `https://inkling.velum.sh/v1`.
