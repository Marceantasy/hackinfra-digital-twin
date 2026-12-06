# app/: frontend (Vite + React + deck.gl + MapLibre)

Mapa de la red con las calles coloreadas según la ocupación, íconos de semáforo, pare y ceda el paso, los vehículos y un riel de control (play/pausa, velocidad, demanda y periodo).

**Despacho de emergencia (Fase 3):** se elige ambulancia o bomberos y la estrategia, luego origen (A) y destino (B) con dos clics en el mapa (se ajustan al cruce más cercano) y `Despachar` llama a `POST /trip`. La ruta se dibuja en blanco, el vehículo se destaca con un halo, los cruces donde esperó quedan marcados en rojo (y en verde los semáforos que le dieron prioridad) y la tarjeta de resultados muestra la demora, `T_libre` vs `T_real`, detenciones, el tramo más lento, dónde esperó y el efecto en el resto del tráfico. Sin API (respaldo) el viaje se estima en el navegador (ver abajo).

## Correr
```bash
cd app
npm install
npm run dev          # http://localhost:5173
```

**Fuente de datos:**
- Si la API responde en `http://localhost:8000` (`uvicorn api.main:app --port 8000` en la raíz), el mapa usa `GET /network` y el WebSocket `/sim/stream` (**en vivo**).
- Si no responde, reproduce en bucle el respaldo precalculado del recorte de la demo (`data/demo/network.geojson` y `frames.jsonl`, generados con el motor real por `data/build_demo.py`). El despacho sin API se **estima en el navegador** (`src/data/offlineTrip.js`): ruta real sobre el recorte (Dijkstra por arcos, respetando los giros de cada semáforo), espera esperada en cada rojo (`r²/2C`, `SUPUESTO`) y descarga de las filas del frame actual (2 s por vehículo y pista, `SUPUESTO`). Con prioridad no espera rojos y despeja la mitad de la fila (`SUPUESTO`). La tarjeta lo marca como "estimación sin motor" y no muestra el efecto en el resto del tráfico.
- Para la demo, levanta la API con el recorte: `DATA_DIR=data/demo uvicorn api.main:app --port 8000` (decisión 0016).
- Para forzar una fuente: `?fuente=mock` o `?fuente=vivo`. Para otra URL de la API: `VITE_API_URL=http://... npm run dev` (y opcionalmente `VITE_WS_URL=ws://.../sim/stream`; por defecto se deriva de `VITE_API_URL`).

La demanda y el periodo llaman a `POST /sim/start`, que reinicia el motor, así que solo funcionan en vivo. Play/pausa y la velocidad llaman a `POST /sim/control`.

## Estructura
| Archivo | Qué hace |
|---|---|
| `src/data/useSimulation.js` | Elige la fuente (API o mock), recibe los frames y expone los controles |
| `src/data/network.js` | Prepara `network.geojson`: arcos, doble sentido, nodos con control y bounds |
| `src/map/MapView.jsx` | Capas deck.gl: calles (`PathLayer`), vehículos (`ScatterplotLayer`) y controles (`IconLayer`) |
| `src/map/colors.js` | Escala de ocupación (asfalto → tiza → sodio → freno) |
| `src/map/icons.js` | Íconos SVG de semáforo, PARE y CEDA |
| `src/ui/Rail.jsx` | Riel de control: despacho, estado de la red, controles, calles más cargadas y leyenda |
| `src/data/useTrip.js` | Estado del despacho: tipo, estrategia, A/B con clics y `POST /trip` (o mock) |
| `src/ui/Dispatch.jsx` | Sección de despacho del riel |
| `src/ui/TripCard.jsx` | Tarjeta de resultados del viaje sobre el mapa |
| `src/theme.css` | Tokens de diseño y estilos |

## Diseño
Sigue la skill `interface-design` (`.claude/skills/interface-design/`). La dirección es una sala de control de tránsito de noche: fondo de asfalto cálido, un solo acento (luz de sodio) y las calles que se encienden de tiza a rojo de freno a medida que se llenan. Fuente Barlow (inspirada en la señalética vial). La profundidad se marca solo con bordes y el espaciado usa una base de 4 px.

- Al despachar, la emergencia aparece de inmediato y recorre su ruta ("en camino"); la tarjeta con las estadísticas finales se muestra recién cuando llega a destino (`src/data/useTripProgress.js`). Sin API, el vehículo estimado recorre la ruta con su propio reloj (respeta pausa y velocidad) y se detiene en los cruces donde espera.
- Semáforos en tiempo real: cada acceso con semáforo tiene una luz sobre la calle, justo antes del cruce, que cambia a verde, amarillo (fase de despeje tras su verde) o rojo con la fase de cada frame (`/signals` + `frame.signals`). Las calles cambian de color con una transición suave.
- A y B quedan donde se hace clic (proyectados sobre la calle más cercana); el motor parte y termina en el cruce más cercano a ese punto.
- Solo se dibujan los vehículos de emergencia, con una sirena (círculo que alterna rojo y azul cada 0,3 s). Velocidades: 0,25×, 0,5×, 1×, 5× y 20×; el movimiento se suaviza entre frames.
- Semáforos: cada calle que llega a un cruce tiene su luz (verde, amarillo o rojo en tiempo real). Mientras el motor modifica un semáforo para darle prioridad a la emergencia (`preempt` en el frame o, sin API, la línea de tiempo del viaje estimado), aparece encima un **"!" azul** del mismo tamaño que el ícono del semáforo. Ya no se dibujan círculos de espera ni de prioridad sobre los cruces: esos datos están en la tarjeta del viaje.
- En el mapa, los semáforos a menos de 35 m se dibujan como un solo ícono por cruce (`CLUSTER_M` en `src/data/network.js`, igual que en `data/build_demo.py`).
- `SUPUESTO`: se cuenta un arco como "saturado" con ocupación ≥ 80 % (`src/map/colors.js`). Escala de las calles: blanco (0 %) → amarillo (40 %) → rojo (80 % o más); entre dos colores, mezcla por centro de masa según cuál está más cerca.
- Los clics para elegir A/B se escuchan en el contenedor del mapa y no con `onClick` de deck.gl, porque su reconocedor de gestos perdía clics mientras llegaban frames.
- Los sentidos de una calle de doble sentido se dibujan desplazados a su derecha (se maneja por la derecha en Chile).
