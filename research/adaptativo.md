# Vaciado adaptativo: resultados

Decisión 0020. Datos: `adaptativo-ajuste.csv` (semillas 1-4, márgenes 3-12 s) y `adaptativo-evaluacion.csv`
(semillas 5-12, margen 9 s). Mismo tráfico para todas las variantes; comparado contra `prioridad`. Red real de
`data/` (70 semáforos), 4 viajes por semilla, ventana de 900 s. Reproducir con `sim/adapt_sweep.py`.

## Ajuste (semillas 1-4): cambio medio de la demora de la ambulancia vs `prioridad`
| Variante | calibrado | ×1,25 |
|---|---|---|
| vaciado fijo (k=5, w=0,6) | −10,7 s | −55,7 s |
| adaptativo, margen 3 s | −18,3 s | −71,0 s |
| adaptativo, margen 6 s | −19,9 s | −74,1 s |
| **adaptativo, margen 9 s** | **−20,7 s** | **−74,5 s** |
| adaptativo, margen 12 s | −20,7 s | −82,9 s (cola transversal +6 %) |

El beneficio se satura hacia 9-12 s; se eligió 9 s por el menor costo para la transversal en punta calibrada.

## Evaluación (semillas 5-12, 32 viajes por escenario), vaciado adaptativo vs `prioridad`
| Escenario | demora `prioridad` | Δ media | Δ mediana | mejora | empeora | no llegan (adapt / prio) | cola de la red |
|---|---|---|---|---|---|---|---|
| calibrado (×0,55) | 12,6 s | −11,6 s | −6,6 s | 78 % | 0 % | 0 / 0 | −0,3 % |
| ×1,25 | 172 s | −136 s | −35 s | 94 % | 0 % | 0 / 0 | −4,7 % |
| ×1,5 | 426 s | −261 s | −130 s | 88 % | 12,5 % | 0 / 0 | −5,1 % |
| avenida (bloqueo) | 709 s | −147 s | −6,5 s | 53 % | 25 % | 6 / 5 | −0,5 % |
| entradas (bloqueo) | 784 s | −203 s | −13,5 s | 75 % | 16 % | 1 / 0 | −0,7 % |

Para el vaciado fijo, en los mismos 160 viajes: calibrado −4,3 s (mediana −1,0), ×1,25 −87 s, ×1,5 −94 s.

## Limitaciones
- Sesgo de selección reducido (margen ajustado con otras semillas), pero la demanda es sintética.
- En bloqueo total ningún mecanismo del semáforo destraba una cola por spillback.
- Sin la salvaguarda de 60 s (primera versión), la ambulancia mejoraba más en bloqueo total pero la red empeoraba un 3 %
  y 2 viajes de 32 no llegaban en `entradas`.
- Sin medir: combinación con `ruteo_prioridad` (otra sesión) y la espera máxima de una transversal.
