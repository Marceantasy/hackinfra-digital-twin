# 0016: Recorte de la demo con un semáforo por cruce

- **Fecha / hora:** 2026-12-05, 22:15
- **Estado:** Propuesta (la decidió Conso; falta que Marcelo y Mario la validen)
- **Quién decide:** Conso, con Marcelo y Mario informados

## Contexto
La red completa de Irarrázaval (decisión 0007, radio de 800 m) se ve muy cargada en el mapa para la demo. Además, OSM parte cada avenida con bandejón en varios nodos a 10–15 m entre sí, cada uno con su semáforo. En Irarrázaval con Pedro de Valdivia hay 4 semáforos en un mismo cruce. Conso pidió:
1. mostrar y simular solo una parte del mapa;
2. asumir que todo cruce tiene semáforo;
3. que nunca haya dos semáforos seguidos muy cerca.

## Opciones consideradas
1. **Recortar y agrupar solo al dibujar:** es rápido, pero el motor seguiría simulando otra red y otros semáforos, y lo que se ve no coincidiría con lo que se mide.
2. **Un set de datos `data/demo/` que usan el motor y el frontend:** lo que se ve coincide con lo que se simula, a cambio de mantener otro set de datos.

## Decisión
Opción 2. `data/build_demo.py` genera `data/demo/`:
- **Área:** el rectángulo `[-70.6105, -33.4565] – [-70.5985, -33.4518]`, que cubre Irarrázaval entre Campos de Deportes y Suecia más ~200 m de transversales. Quedan 111 arcos y 28 cruces.
- **Semáforos:** `SUPUESTO`, todo nodo con 3 o más vecinos es un cruce con semáforo, y los nodos de cruce a menos de 35 m son el mismo cruce. Cada cruce tiene **un solo controlador**: todos sus nodos comparten ciclo y reparto de verdes (Webster sobre el acceso más cargado de cada eje). Los pares y ceda el paso del recorte pasan a semáforo.
- **Despeje del cruce:** los arcos internos de un cruce (entre dos de sus nodos) tienen paso en todas las fases. Sin esto, los que doblan a la izquierda llenan la "caja" esperando la otra fase y la bloquean. Pasó al probar: con 100 % de demanda había 772 viajes pendientes, y con la regla quedan 78.
- **Demanda:** `SUPUESTO` de 4.000 veh/h en hora punta. Con 100 % la red fluye con algo de congestión; con 150 % se satura.
- **Respaldo:** también genera `frames.jsonl` (3 minutos simulados desde el minuto 10, un frame cada 2 s). El frontend lo reproduce cuando no hay API.

## Consecuencias
- La API usa el recorte con `DATA_DIR=data/demo`. La de por defecto sigue siendo `data/`, así que no cambia nada para quien no lo pida.
- Los resultados de `data/` y de `data/demo/` no son comparables entre sí: el área, la demanda y los semáforos son distintos.
- Si se cambia el área o el radio de agrupación, hay que correr de nuevo `python data/build_demo.py`.
- Si el equipo prefiere los semáforos reales de OSM, basta con no usar `data/demo/`.
