# Experimento 1: dosificación móvil de entradas (sáb 5 dic, noche)

**Resultado: no entrega una mejora fiable sobre la prioridad semafórica sola y no vacía la avenida.**
Demanda sintética sin calibrar (`SUPUESTO`), red completa de Irarrázaval, estrategia base `prioridad`, ventana de 900 s.

## Qué se probó
Una "ambulancia futura" va k cruces adelante; desde ahí un BFS de radio r. En los semáforos alcanzados se quita
`f0·e^(-d/λ)` del verde del movimiento hacia la ruta, con compensación posterior opcional (`sim/engine.py`).

## Datos
- `dosificacion.csv`: grilla k=2,3,5,8 × r=0..5 × 3 intensidades × compensación, 4 escenarios, semillas 1-3.
  **Incompleta** (corte por límite de tiempo: solo `general125` y `general150` tienen los 12 trabajos) y con el motor
  **anterior** al PR #17.
- `dosificacion-validacion.csv`: k=3,5 × r=0,1, semillas 4-11, 4 escenarios, 128 trabajos completos, motor con PR #17.

## Resultados
- **r grande empeora:** r=3 a 5 sube el atasco (+1,5 a +3,4 %) y la ambulancia pierde 24 a 51 s en promedio.
- **La fila de la ruta no baja** (150 %: 126 autos sin dosificar; 126,0 a 127,9 con ella). La red completa pasa de
  883 a 888-907 autos en fila y completa 10 a 42 viajes menos.
- **Mejor validada:** k=5, r=0, f0=0,5, con compensación: ambulancia -39 s en promedio (gana 24, pierde 5, n=90),
  red +0,2 %. La mediana es 0 s.

## Advertencias
- Con esa configuración la ambulancia **no llegó** en 38 corridas contra 30 sin dosificar; el promedio solo usa
  los casos en que llegó en ambas, así que probablemente la favorece.
- Las candidatas se eligieron entre 144 combinaciones; los pares no son independientes (comparten semilla y escenario).
- Red saturada: decenas a más de 100 entradas forzadas del anti-bloqueo por ventana.

## Por qué (hipótesis, sin verificar)
El tiempo quitado a la entrada no se le da a la avenida, hay pocos accesos laterales con semáforo y solo ~12 % de
quienes pasan por ellos viran hacia ella.

## Reproducir
`python -m sim.dose_sweep --seeds 4 5 6 7 8 9 10 11 --k 3 5 --r 0 1 --csv research/dosificacion-validacion.csv`
