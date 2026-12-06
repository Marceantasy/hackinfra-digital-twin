# E4: replanificación, aviso previo y verde propagado

Datos y análisis de la decisión 0024. Se compara por `t_real_s` (tiempo desde la salida).

- `barrido.csv`: 5 escenarios × semillas 5-12 × 4 trayectos × 9 variantes (umbrales por defecto).
- `barrido-sensible.csv`, `validacion-sensible.csv`: replanificación con umbrales 3 %/5 s (ajuste y validación con semillas 1-4, 13-16).
- `barrido-spill.csv`, `validacion-spill.csv`: verde propagado (ajuste sin tocar parámetros y validación).
- `analisis.py <csv>`: tabla por escenario y variante.

Reproducir: `python -m sim.replan_sweep --seeds 5 6 7 8 9 10 11 12 --csv research/replan/barrido.csv`
- `vs-anticipada.csv`, `anticipada-spill.csv`, `validacion-anticipada-spill.csv`: comparación con `anticipada_ruteo` (decisión 0023) y con el verde propagado encima (ajuste y validación).
- `intens/*.csv`, `tabla_intens.py`: barrido de intensidades del verde propagado (ajuste, semillas 5-12); `validacion-intenso.csv`, `validacion-base-spill.csv`: validación de `intenso` (semillas 1-4, 13-16).
