# Experimento 3: vaciado + dosificación juntos

**Resultado: la combinación no mejora de forma fiable al vaciado solo y sube el atasco.**
`python -m sim.combo_sweep` (`combinado.csv`): 5 escenarios × 8 semillas × 4 trayectos = 160 casos, 14 variantes cada uno
(prioridad sola, vaciado k=5 w=0,6, dosificación sola y ambos, con r=0,1 y 3 intensidades), compensación apagada,
mismo estado de tráfico. Contra `prioridad` sola:

| Variante | Punta calibrada: ambulancia / red / transversales | Congestión extrema: ambulancia / red / transversales |
|---|---|---|
| Vaciado | -5,3 s / +0,45 % / +1,3 % | -93 s / +0,03 % / -0,2 % |
| Dosificación sola (r=0, suave) | -0,2 s / +0,9 % / +2,3 % | -48 s / +0,5 % / +1,7 % |
| Ambos (r=0, suave) | -6,1 s / +0,9 % / +5,5 % | -74 s / +0,7 % / +1,7 % |

- Ambos menos vaciado solo: en punta calibrada, entre -0,3 y -3,3 s; en extremo, entre +5 y -22 s con intervalos que
  incluyen el 0. Con r=1 la ambulancia empeora en 8 a 21 % de los casos (vaciado solo: 2 %).
- Con r=0 la dosificación sola casi no hace nada en punta calibrada (≤ 0,6 s).
- Conclusión: el vaciado explica casi toda la ganancia; sumar la dosificación cuesta atasco y transversales.

Los límites del experimento 2 aplican (demanda sintética, k y w elegidos con estos datos, casos no independientes).
