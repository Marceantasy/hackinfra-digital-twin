# STATE: marcelo/fluidez

- **Actualizado:** 01:15 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 5 · fluidez de la demo
- **Estado:** PR abierto, pasando critic
- **Objetivo:** que la ambulancia no frene de golpe ni avance a saltos, y que la red no arranque vacía

## Hecho
- Diagnóstico: el motor está bien (en verde espera la descarga de la fila, 2 s por auto). El problema es el dibujo: la posición choca de golpe con la cola de la fila y los autos en fila saltan 7 m cuando sale el de adelante
- Congestión "casi nula": la simulación parte vacía y el slider la reinicia vacía (al 150 %, 16 calles amarillas a los 5 min y 134 a los 60 min)

## En curso / sigue
- Hecho: SmoothFrames (frenazos bruscos de la ambulancia 58 → 3; avance irregular en la fila 56 → 16), precalentamiento de 30 min (0,2 s), reinicio que espera a las emergencias, ciclo según el perfil, make demo-recorte. 83 tests
- critic → merge

## Archivos y carpetas que toco
- sim/frames.py, api/main.py (SimManager), Makefile, scripts/demo.sh, tests/test_fluidez.py (nuevo)

## Interfaces que cambio y que afectan a otros
- Formato de frames igual (contrato 0006). Cambian las posiciones (más suaves) y `speed` pasa a ser la velocidad dibujada
- **Conso:** la simulación ya no parte en t=0 (parte en t≈1800 s); tu historial lo detecta igual (t baja al reiniciar)

## Bloqueos y avisos
- ninguno
