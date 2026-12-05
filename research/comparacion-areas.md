# Comparación de áreas candidatas (insumo de la decisión 0007)

Generado con `python data/extract_network.py --compare --radius 800` desde OpenStreetMap.
Radio: 800 m (cuadrado de 1600 m de lado). Los centros son `SUPUESTO`.

| Área | Centro | Nodos | Arcos | km | Cruces con semáforo | Pares | Ceda el paso | Controles sin cruce | Arcos sin pistas | Arcos sin velocidad |
|---|---|---|---|---|---|---|---|---|---|---|
| Providencia–Alameda | -33.4372, -70.6345 | 266 | 449 | 42.4 | 64 | 13 | 23 | 3 | 24 % | 42 % |
| Irarrázaval | -33.4545, -70.6045 | 311 | 610 | 47.6 | 70 | 20 | 29 | 2 | 17 % | 53 % |
| Vicuña Mackenna | -33.456, -70.63 | 285 | 541 | 46.4 | 63 | 42 | 56 | 2 | 18 % | 42 % |

## Cómo se cuenta
- Cada semáforo, pare o ceda se asigna al cruce más cercano (máx. 50 m, `SUPUESTO`).
- Una avenida de doble calzada puede contar como dos cruces.
- "Controles sin cruce" son los que quedan a mitad de cuadra (por ejemplo, cruces peatonales).
- Solo se conserva la componente fuertemente conexa de la red para autos.

## Reglas para atributos faltantes (`SUPUESTO`)
| Tipo de vía | Pistas por sentido | Velocidad máxima (km/h) |
|---|---|---|
| motorway | 3 | 80 |
| trunk | 3 | 60 |
| primary | 3 | 50 |
| secondary | 2 | 50 |
| tertiary | 2 | 50 |
| unclassified | 1 | 40 |
| residential | 1 | 40 |
| living_street | 1 | 20 |
| otro | 1 | 40 |

Las vías `*_link` usan la regla de su tipo base. Si `lanes` es el total de una calle de doble sentido, se divide por 2.
