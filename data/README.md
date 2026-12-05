# data/: red, semáforos y demanda

- `mock/`: datos FALSOS que siguen el contrato de la decisión 0006, para trabajar en paralelo. Se regeneran con `python data/mock/make_mocks.py`.
- Datos reales (Irarrázaval, decisión 0007): `network.geojson`, `signals.json`, `demand.csv` y `demand_profile.json`, en esta carpeta. Se regeneran con:
  ```bash
  python data/extract_network.py --area irarrazaval   # red desde OpenStreetMap
  python data/build_demand.py                          # demanda OD y semáforos (Webster)
  ```
- La red es © colaboradores de OpenStreetMap (licencia ODbL).
- Es real la red y la ubicación de los controles. La demanda (6.000 veh/h) y los tiempos de semáforo son `SUPUESTO`, sin calibrar.
- `raw/` está en `.gitignore` (descargas pesadas de OSM).
