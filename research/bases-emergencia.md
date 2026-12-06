# Bases de emergencia cerca del área (Irarrázaval)

Fuente: **OpenStreetMap**, consultado con OSMnx (`features_from_point`, radio de 3 km desde `[-33.4545, -70.6045]`) el 5 dic 2026. Las direcciones son las de OSM.
"Cruce más cercano" es el nodo de `data/network.geojson` que la API usa al hacer clic (`net.nearest_node`). Solo los que quedan a menos de ~250 m de la red sirven como origen o destino real dentro del área.

## Bomberos (orígenes para `bomberos`)
| Base | Dirección (OSM) | lat, lon | Distancia al centro | Cruce más cercano (distancia) | ¿Dentro del área? |
|---|---|---|---|---|---|
| **1.ª Cía. Bomberos de Ñuñoa** | Capitán Orella 2164 | -33.45266, -70.60860 | 432 m | `n267337335` (58 m) | ✅ |
| **2.ª Cía. Bomberos de Ñuñoa** | Av. Antonio Varas 2778 | -33.45264, -70.60892 | 460 m | `n267337335` (38 m) | ✅ |
| **5.ª Cía. Bomberos de Ñuñoa** | Av. Grecia 2483 | -33.46269, -70.60567 | 918 m | `n251263228` (150 m) | ✅ (borde sur) |
| Cuartel General Bomberos de Ñuñoa | Av. José Pedro Alessandri 845 | -33.46246, -70.59852 | 1046 m | `n5994466887` (231 m) | ⚠️ borde |
| 4.ª Cía. Bomberos de Ñuñoa | Av. Echeñique 4257 | -33.44679, -70.58643 | 1885 m | — (914 m) | ❌ fuera |
| 13.ª Cía. Bomberos de Santiago | Eliodoro Yáñez 975 | -33.43398, -70.62169 | 2787 m | — | ❌ fuera |

## Salud (destinos y orígenes para `ambulancia`)
| Lugar | Dirección (OSM) | lat, lon | Distancia al centro | Cruce más cercano (distancia) | ¿Dentro del área? |
|---|---|---|---|---|---|
| **Hospital de Carabineros (Hoscar)** | Av. Antonio Varas 2500 | -33.44987, -70.60895 | 661 m | `n251241628` (111 m) | ✅ |
| SAPU El Aguilucho | El Aguilucho 3235 | -33.44319, -70.59776 | 1406 m | — (520 m) | ❌ fuera |
| SAPU Ñuñoa | Los Jardines 980 | -33.46469, -70.58969 | 1783 m | — (764 m) | ❌ fuera |
| Hospital del Salvador / Instituto del Tórax / Neurocirugía | Av. Salvador / J. M. Infante | ~-33.437, -70.623 | ~2,5 km | — | ❌ fuera (al norte) |

**SAMU:** OSM no tiene bases SAMU (`emergency=ambulance_station`) mapeadas en un radio de 3 km. En la demo, la ambulancia puede partir del **Hospital de Carabineros** o de un punto de Irarrázaval (`SUPUESTO`) y dirigirse hacia el poniente, rumbo a los hospitales de Av. Salvador.

## Escenarios de demo sugeridos
1. **Bomberos:** de la **2.ª Cía. de Ñuñoa** (Antonio Varas 2778, a una cuadra de Irarrázaval) hacia el oriente por Irarrázaval, hasta el extremo del área. Es una historia real y local: la compañía está a 460 m del centro del área.
2. **Ambulancia:** de un punto en Irarrázaval oriente hacia el **Hospital de Carabineros** (Antonio Varas 2500), o hacia el poniente, rumbo a los hospitales de Av. Salvador.
3. En el pitch: "la 2.ª Compañía de Ñuñoa está a una cuadra de Irarrázaval: cada semáforo en rojo en su salida es tiempo perdido".
