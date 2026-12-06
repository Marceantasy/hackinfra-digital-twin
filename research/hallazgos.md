# Hallazgos del modelo

## 1. Bloqueo circular (gridlock) y entradas forzadas
**Qué pasa.** Una fila espera espacio en la calle siguiente, que a su vez espera a otra, hasta cerrar un círculo. En el simulador nadie puede salir: cada auto tiene una ruta fija y cada calle un cupo exacto. Con la red real de Irarrázaval y demanda normal quedaban 332 viajes atascados para siempre.

**En la realidad** el bloqueo de cruces existe, pero rara vez es definitivo: los conductores se arriman, cambian de ruta, ceden el paso o interviene Carabineros. El modelo probablemente se traba más fácil y de forma más definitiva que la calle.

**Cómo lo resolvemos (PR #11).** Si la primera de una fila lleva 120 s (`SUPUESTO`) sin espacio adelante, entra igual, respetando semáforos, pare, ceda el paso y prioridad. Cada caso queda en `sim.gridlock_releases`. Con el arreglo se completan 2528/2528 viajes (19 entradas forzadas).

**Entradas forzadas medias por viaje de emergencia medido** (40 recorridos por nivel, 5 semillas, demanda `SUPUESTO` sin calibrar):

| Demanda | Base | Prioridad | Ruteo | Ruteo + prioridad |
|---|---|---|---|---|
| x1,0 | 1,2 | 2,0 | 1,2 | 1,2 |
| x1,5 | 22,9 | 21,9 | 18,0 | 18,6 |

**Para la ficha y el pitch.** Las demoras a demanda alta probablemente son optimistas. Al reportarlas hay que decir cuántas entradas forzadas hubo.

**Idea por probar (dosificación).** Dar más rojo, de forma dinámica, a los accesos que entran a la avenida, para que no se llene ni se cierren círculos. Medir demora total de la zona, filas en las calles laterales y entradas forzadas, con y sin dosificación. Riesgo: que el taco solo se traslade a las laterales.
