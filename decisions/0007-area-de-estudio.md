# 0007: Área de estudio

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** Mario (equipo informado), con los datos de `research/comparacion-areas.md`

## Contexto
Había que definir el centro `[lat, lon]` y el radio. El área necesita semáforos y pares suficientes en OSM para que el gemelo sea creíble, un eje semaforizado largo para la ola verde y ser chica para simular en vivo.

El Cortijo / Vespucio Norte (caso opcional del track) queda fuera: es un acceso de autopista y nuestro caso son las calles urbanas.

## Opciones consideradas
Radio 800 m. Detalle y método en `research/comparacion-areas.md`.

| Área | Arcos | Cruces con semáforo | Pares / ceda | Sin pistas / sin velocidad | Nodos con semáforo en el eje principal |
|---|---|---|---|---|---|
| Providencia–Alameda | 449 | 64 | 13 / 23 | 24 % / 42 % | 11 |
| **Irarrázaval** | 610 | 70 | 20 / 29 | 17 % / 53 % | **24** |
| Vicuña Mackenna | 541 | 63 | 42 / 56 | 18 % / 42 % | 15 |

## Decisión
**Irarrázaval**, centro `[-33.4545, -70.6045]` (`SUPUESTO`), radio 800 m. Av. Irarrázaval es el eje semaforizado más largo de las tres opciones.

## Consecuencias
- Los datos reales quedan en `data/` y la API los usa por defecto en vez de los mocks.
- Más de la mitad de los arcos no traen velocidad máxima en OSM y se rellenan por tipo de vía.
- Hay menos pares y ceda el paso mapeados que en Vicuña Mackenna.
