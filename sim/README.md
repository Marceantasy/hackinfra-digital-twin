# sim/: motor del simulador

Simulador mesoscópico de eventos discretos (decisiones 0003, 0005 y 0010).

| Archivo | Qué hace |
|---|---|
| `engine.py` | Motor: colas FIFO por arco, semáforos por movimiento, pare, ceda el paso, spillback, headway de saturación, métricas de viaje y `sim.copy()` |
| `network.py` | Lee `network.geojson` y `signals.json` (contrato 0006); a los semáforos sin programación les asigna uno por defecto de 2 fases por eje |
| `demand.py` | Tráfico de fondo: llegadas de Poisson desde `demand.csv` × perfil punta/valle × multiplicador; ruteo por camino más corto |
| `frames.py` | Frames del contrato 0006 (ocupación por arco, posición de los vehículos, fase de los semáforos). `SmoothFrames` (usado por la API en vivo) dibuja los vehículos con aceleración y frenado limitados (2,5 y 4 m/s², `SUPUESTO`) y frena con anticipación ante filas, rojos o pares. Se detienen 10 m antes del cruce, detrás de la luz dibujada. Si el motor ya cruzó y la luz cambió, el dibujo cruza en ese momento (salto ≤ 40 m, excepcional), y la prioridad de una emergencia se sigue mostrando hasta que su dibujo pasa. Nunca adelanta al motor ni retrocede |
| `emergency.py` | Ambulancia (1 unidad) y bomberos (2 unidades); ruta estática vs. A* con colas; estrategias `base`, `prioridad`, `ruteo`, `ruteo_prioridad`, `prioridad_vaciado` y `vaciado_adaptativo`; `run_trip` mide `T_libre`, `T_real`, demora, detenciones, tramo más lento y el efecto en el tráfico de fondo, sobre una copia del estado |
| `scenario.py` | Arma un escenario completo desde una carpeta de datos + CLI |

## Uso
```bash
python -m sim.scenario --data data/mock --minutes 30 --mult 1.0 --period punta --out outputs/frames.jsonl
```
```python
from sim.scenario import build_scenario
from sim.frames import build_frame
sc = build_scenario("data/mock", demand_mult=1.2, period="punta", seed=42, horizon_s=3600)
sc.sim.run(300)                      # avanzar a t = 300 s
frame = build_frame(sc.sim, sc.net)  # dict listo para enviar por WebSocket
alt = sc.sim.copy()                  # bifurcar para otra estrategia (mismo tráfico)
```
Para usar la red real basta con cambiar `--data data` cuando existan `data/network.geojson`, `data/signals.json` y `data/demand.csv`.

## Supuestos (`SUPUESTO`)
- Vehículo de 7 m; headway de saturación de 2 s por pista; pare de 2 s.
- En pares y ceda el paso, los accesos secundarios son los de menos pistas o menor velocidad. Si todos son iguales, todos son secundarios.
- Semáforo por defecto: ciclo de 90 s, 2 fases por eje N-S / O-P, 5 s de todo rojo por fase. Se reemplaza por Webster (`signals.json`).
- Un movimiento que no aparece en `signals.json` hereda el verde de su arco de entrada.
- **Anti-bloqueo circular (`SUPUESTO`: 120 s sin fuente; SUMO usa 300 s):** si la cabeza de una fila lleva más de 120 s (`GRIDLOCK_RELEASE_S`) **seguidos sin espacio en el arco siguiente** (el plazo se reinicia apenas hay espacio, aunque esté esperando un rojo), entra al arco siguiente aunque exceda su capacidad (equivale al *teleport* de SUMO). Las entradas forzadas quedan en `sim.gridlock_releases`. Con la red de Irarrázaval a 30 min de demanda hay 19 entradas forzadas al 100 % y 87 al 150 %. Se desactiva con `sim.gridlock_release_s = None`.
- Sin U-turns salvo en calles ciegas.
- **Rendimiento:** `sim.copy()` es una copia propia equivalente a deepcopy (decisión 0010). Con `sim.purge_completed_s` (la API usa 300 s), los viajes terminados se borran de memoria y quedan en `n_purged` y `purged_tt_sum`. Los vehículos que no caben en su arco de origen esperan en `edge.origin_queue` y entran cuando se libera espacio, sin reintentos periódicos. OSM no trae restricciones de giro.
