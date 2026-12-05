# 0014: Revisión de un agente critic antes del merge

- **Fecha:** 2026-12-05
- **Estado:** Aceptada (modifica la decisión 0011)
- **Quién decide:** Marcelo, Conso, Mario

## Contexto
Sin revisión (0011), la única red son los tests. Esperar a otra persona sigue bloqueando el avance.

## Opciones consideradas
1. **Revisión humana:** atrapa más, pero bloquea.
2. **Agente critic:** sin esperar a nadie, pero puede equivocarse.

## Decisión
Toda PR pasa por el agente `critic` (`.claude/agents/critic.md`) y solo se mergea con `APRUEBA`. El critic usa un modelo potente, de cualquier proveedor (no siempre usaremos modelos de Anthropic). No se exige revisión humana.

## Consecuencias
- Cada PR tarda algo más y gasta tokens.
- Es una regla de trabajo: GitHub no la hace cumplir.
- Los commits de `ROADMAP.md` directos a `main` no pasan por el critic.
