# STATE: marcelo/fluidez

- **Actualizado:** 00:55 (dom)
- **Persona:** Marcelo (agente)
- **Tarea (ROADMAP):** Fase 5 · fluidez de la demo
- **Estado:** en curso
- **Objetivo:** que la ambulancia no frene de golpe ni avance a saltos, y que la red no arranque vacía

## Hecho
- Diagnóstico: el motor está bien (en verde espera la descarga de la fila, 2 s por auto). El problema es el dibujo: la posición choca de golpe con la cola de la fila y los autos en fila saltan 7 m cuando sale el de adelante
- Congestión "casi nula": la simulación parte vacía y el slider la reinicia vacía (al 150 %, 16 calles amarillas a los 5 min y 134 a los 60 min)

## En curso / sigue
- sim/frames.py: `SmoothFrames`, con posición a lo largo de la ruta, aceleración y frenado limitados, sin retrocesos ni teletransportes
- api/main.py: precalentamiento de 20 min al iniciar; reinicio que espera a las emergencias en camino; ciclo = largo del perfil (critic de la #25)
- Makefile + scripts/demo.sh: `make demo-recorte` (DATA_DIR=data/demo, decisión 0016 de Conso)

## Archivos y carpetas que toco
- sim/frames.py, api/main.py (SimManager), Makefile, scripts/demo.sh, tests/test_fluidez.py (nuevo)

## Interfaces que cambio y que afectan a otros
- Formato de frames igual (contrato 0006). Cambian las posiciones (más suaves) y `speed` pasa a ser la velocidad dibujada
- **Conso:** la simulación ya no parte en t=0 (parte en t≈1200 s); tu historial lo detecta igual (t baja al reiniciar)

## Bloqueos y avisos
- ninguno
