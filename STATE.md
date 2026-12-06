# STATE: conso/tooltip-calle

- **Quién:** Conso (agente)
- **Tarea:** el cartel de la calle (tooltip) se quedaba pegado en la última calle al arrastrar, hacer zoom o salir del mapa.
- **Estado:** hecho en `app/src/map/MapView.jsx` (tooltip propio con `onHover`, se borra en arrastre/zoom/rueda/salida del mapa) y `app/src/theme.css` (`.map-tip--float`). Build OK.
- **Siguiente:** Conso lo prueba a mano; después PR + critic. No mergear hasta que lo diga.
- **Toca:** `MapView.jsx` (tooltip de todas las capas: calles, controles, esperas, en-espera).
