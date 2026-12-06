# Terreno: costos, permisos e incentivos

## Costos (referencias internacionales; `SUPUESTO` para Chile)
| Ítem | Costo de referencia | Fuente |
|---|---|---|
| Equipo de prioridad por cruce semaforizado | **~USD 4.000** por semáforo (2022, incluye costos asociados) | [USDOT ITS Costs, 2023-B01807](https://www.itskrs.its.dot.gov/2023-b01807) |
| Sistema GPS (Palm Beach, Florida) | **USD 4.000 por cruce + USD 2.000 por vehículo** | [USDOT ITS](https://www.itskrs.its.dot.gov/its/benecost.nsf/ID/ed6eebfbdc56ecf4852570ba0075d8d7) |

**Estimación para nuestro caso (`SUPUESTO`, sin instalación local ni IVA):**
- Av. Irarrázaval dentro del área: **24 nodos con semáforo** (OSM, decisión 0007 y `research/comparacion-areas.md`) × USD 4.000 ≈ **USD 96.000**. Pueden ser menos cruces reales, porque algunas intersecciones grandes tienen 2 nodos con semáforo a pocos metros.
- Flota cercana (ver [`bases-emergencia.md`](bases-emergencia.md): 1.ª, 2.ª y 5.ª Cía. de Bomberos de Ñuñoa dentro del área, más ambulancias): p. ej. 10 vehículos × USD 2.000 = USD 20.000 (`SUPUESTO`, el número de vehículos no tiene fuente).
- Total del orden de **USD 115.000 (~CLP 105 millones)**, sin contar la integración con el sistema central.
- **Variante sin hardware en los vehículos:** la prioridad se puede activar desde la central con el GPS que ya tienen las ambulancias (como propone la UOCT de Concepción), sin emisores por vehículo.

## Quién decide y autoriza
| Actor | Rol | Fuente |
|---|---|---|
| **UOCT** (Unidad Operativa de Control de Tránsito, MTT) | Opera y programa los semáforos de las vías no concesionadas del Gran Santiago. Sería quien implementa la prioridad en su sistema central | [ChileAtiende, información de tránsito](https://chileatiende.gob.cl/fichas/4426-informacion-de-transito-de-santiago); [Guía ciudadana MTT](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf) |
| **MTT / Subsecretaría de Transportes** | Regula. Ya autoriza a los vehículos de emergencia a usar las vías exclusivas de buses | [BCN, resolución vías exclusivas](https://www.bcn.cl/leychile/navegar?idNorma=258205) |
| **Municipalidad de Ñuñoa** | Administra la vialidad local y autoriza obras en la calzada (`SUPUESTO`: rol general de los municipios, sin fuente específica para este caso) | — |
| **SAMU / Servicio de Salud y Cuerpo de Bomberos de Ñuñoa** | Usuarios: aportan el GPS de la flota y los despachos | [Bomberos de Ñuñoa: 11 compañías](https://www.emol.com/noticias/Nacional/2024/08/22/1140466/polemica-medidas-bomberos-nunoa.html) |

## Incentivos y concesiones
- **Irarrázaval no es una vía concesionada:** depende de la UOCT y del municipio, sin concesionaria de por medio. Eso simplifica la implementación.
- **Si se extiende a autopistas concesionadas** (por ejemplo, el caso opcional de El Cortijo / Vespucio Norte): hoy los vehículos de emergencia están exentos de peaje ([BCN Ley Fácil](https://www.bcn.cl/portal/leyfacil/recurso/exencion-del-pago-de-peaje-para-vehiculos-de-emergencia)). Coordinar los accesos con la concesionaria sería un incentivo de seguridad y reputación, y podría incorporarse a los estándares de servicio del contrato (`SUPUESTO`).
- **Argumento para la autoridad:** el gemelo muestra que, con ruteo + prioridad, las colas de las transversales **no suben**, y ese es el principal temor de quien opera los semáforos.

## Piloto propuesto
1. Simular en el gemelo la avenida y la flota reales (hecho).
2. Piloto en los cruces semaforizados de Irarrázaval (24 nodos) con prioridad activada desde la central de la UOCT usando el GPS del SAMU (sin hardware en los vehículos).
3. Medir antes y después: tiempo de llegada, colas de las transversales, reclamos.
