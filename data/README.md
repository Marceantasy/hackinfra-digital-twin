# data/: red, semáforos y demanda

- `mock/`: datos FALSOS que siguen el contrato de la decisión 0006, para trabajar en paralelo. Se regeneran con `python data/mock/make_mocks.py`.
- Datos reales (Irarrázaval, decisión 0007): `network.geojson`, `signals.json`, `demand.csv` y `demand_profile.json`, en esta carpeta. Se regeneran con:
  ```bash
  python data/extract_network.py --area irarrazaval   # red desde OpenStreetMap
  python data/build_demand.py                          # demanda OD y semáforos (Webster)
  ```
- `demo/`: **el recorte de la demo** (decisión 0016). Irarrázaval entre Campos de Deportes y Suecia, con un semáforo por cruce (los nodos a menos de 35 m son un solo cruce con un solo controlador). Trae `network.geojson`, `signals.json`, `demand.csv`, `demand_profile.json` y `frames.jsonl`, un respaldo de 3 minutos que el frontend reproduce sin API. Se regenera con `python data/build_demo.py` y la API lo usa con `DATA_DIR=data/demo`.
- La red es © colaboradores de OpenStreetMap (licencia ODbL).
- Es real la red y la ubicación de los controles. La demanda (6.000 veh/h) y los tiempos de semáforo son `SUPUESTO`, sin calibrar.
- `raw/` está en `.gitignore` (descargas pesadas de OSM).
