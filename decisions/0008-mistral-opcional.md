# 0008: Uso de Mistral AI

- **Fecha:** 2026-12-05
- **Estado:** Reemplazada por 0021 (Velum Labs)
- **Quién decide:** Marcelo, Conso, Mario

## Contexto
Tenemos créditos de Mistral AI (código `HACKINFRAFUTURO26`, ver `AGENTS.md`). No son necesarios para el núcleo del producto.

## Decisión
Mistral es un **extra**: solo se trabaja en él cuando el **Hito C** (comparación de estrategias) esté listo y antes del freeze de las 11:00. Hay dos ideas:
1. Una explicación automática, en lenguaje natural, de los resultados de cada escenario.
2. Preguntas del tipo "¿qué pasa si sube la demanda 30 %?" que se traducen a parámetros del simulador.

## Consecuencias
Ninguna tarea del núcleo depende de Mistral. La key va en `.env` como `MISTRAL_API_KEY`.
