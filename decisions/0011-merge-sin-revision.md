# 0011: Merge sin revisión obligatoria

- **Fecha:** 2026-12-05
- **Estado:** Aceptada (modifica la decisión 0001)
- **Quién decide:** Marcelo

## Contexto
Con 17 horas y roles flexibles, esperar la revisión de otra persona bloquea el avance.

## Decisión
Quien abre un PR lo mergea con squash cuando los tests pasan y la rama está al día con `main`. Si el cambio toca el contrato (0006) o una decisión aceptada, se avisa al equipo antes.

## Consecuencias
- La red de seguridad pasa a ser `pytest -q` + `main` siempre funcional + la sincronización constante.
- Si un PR depende de otro, no hay que borrar la rama base al mergear el primero, porque GitHub cierra el PR dependiente. Lo mejor es abrir los PRs directo contra `main`.
