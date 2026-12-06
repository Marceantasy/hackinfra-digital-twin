# D2: prueba de punta a punta de la demo

**Fecha:** 6 dic, 04:10 · `main` en `9d294fc` · red real (`data/`) · servidor de prueba aparte (API :8794, frontend :5175).

## 1. Pruebas automáticas (API + WebSocket): 21/21 ✅
| Prueba | Resultado |
|---|---|
| API responde `/health` | ✅ datos: `data` |
| Red real cargada | ✅ 610 arcos |
| Reloj avanza en vivo (1×) | ✅ 1827 → 1829 s |
| Stream de frames (WS) | ✅ 366 vehículos, 610 arcos |
| Frames con campos de prioridad (`preempt_edge`, `preempt_green`) | ✅ |
| Pausa detiene el reloj | ✅ |
| Play a 20× | ✅ +30 s simulados en 1,5 s |
| Slider 50 / 100 / 150 %: reinicia precalentada (t = 1800 s) | ✅ rojas al abrir: 2 / 7 / 41 |
| Despacho en las 6 estrategias (`base`, `prioridad`, `ruteo`, `ruteo_prioridad`, `prioridad_vaciado`, `vaciado_adaptativo`) | ✅ todas inyectadas, respuesta de 0,23 a 0,47 s |
| Despacho de bomberos desde la 2.ª Cía. de Ñuñoa | ✅ demora 6,8 s |
| Origen = destino → 422 con mensaje claro | ✅ |
| Estrategia no implementada (`ola_verde`) → 501 | ✅ |
| Emergencias visibles en el stream | ✅ |
| Después de todos los despachos el reloj sigue vivo | ✅ |

Log del servidor: **0 errores**.

## 2. Captura (100 %, dos emergencias en camino)
![Demo al 100 % con una ambulancia y bomberos en camino](img/demo-100-emergencias.png)

Se ve: el mapa base, el flujo animado por sentido, las luces por acceso, los anillos de sirena de las 2 emergencias, "EN VIVO · MOTOR", el reloj precalentado (00:30) y los casos borde con un clic (C2).

## 3. Checklist manual (requiere clics; lo confirma Marcelo)
No se automatiza con navegador por seguridad (abrir el puerto de depuración de Edge quedó bloqueado).
- [ ] **Hito A:** al abrir, el mapa muestra calles con flujo y luces, el indicador dice "EN VIVO · MOTOR" (no "mock") y el reloj avanza.
- [ ] **Hito B:** Ambulancia → "Ruteo+P" → clic en A y B → la ambulancia sale con sirena, recorre la ruta dibujada y al llegar aparece la tarjeta con T_libre, T_real, demora, detenciones y tramo más lento.
- [ ] **Hito C:** la vista comparativa (mapa dividido base | estrategia y resumen) muestra cuánto gana la emergencia y el efecto en el resto del tráfico.
- [ ] Botón "Dos ambulancias se cruzan": ambas llegan y ninguna se dibuja adelantando a la otra.
- [ ] Botón "Ambulancia 20 s detrás de otra": la de atrás nunca adelanta.
- [ ] Botón "Bomberos de la 2.ª Cía. → oriente": sale de Antonio Varas 2778.
- [ ] Velocidades 0,25× / 0,5× / 1× / 5× / 20× y pausa: el flujo se detiene en pausa y el color sigue a la congestión.
- [ ] Slider de demanda: reinicia sin congelarse. Ojo: **mover el slider reanuda la simulación** aunque esté en pausa.

## 4. Hallazgos
1. **Punto caliente en la red completa: Irarrázaval / Pedro de Valdivia.** OSM parte el cruce en varios nodos unidos por tramos internos de 10–11 m (caben 2–3 autos). Cuando uno se llena, bloquea todo el acceso de Pedro de Valdivia: con 100 % hubo una espera de **546 s en un solo cruce** (despacho base que pasa por ahí: 839 s de demora). Es un artefacto del modelo, el mismo que el **recorte de Conso** (`data/demo`, decisión 0016) resuelve agrupando los nodos a < 35 m en un solo controlador.
   - Afecta a las rutas que **entran por Pedro de Valdivia**. Recorriendo **Irarrázaval de poniente a oriente** no aparece: en la red completa la base da 46,9 s de demora (máx. 22 s en un cruce) y ruteo + prioridad 17,9 s; en el recorte, 28,5 s y 0,1 s (máx. 10 s en un cruce).
   - **Para la demo:** usar trayectos sobre Irarrázaval (o los casos borde con un clic) o `make demo-recorte`. A futuro: aplicar esa agrupación a la red completa y recalibrar.
2. **Amarillo ocasional:** desde la #41, una emergencia que va detrás de un auto puede cruzar con luz amarilla en el dibujo (2 de 75 cruces en la prueba de la PR).
3. **El slider reanuda la simulación** aunque esté en pausa (`start()` pone `running = True`).
4. **Ruta "base" con origen fuera de la avenida:** desde (-33.4545, -70.612) la ruta estática zigzaguea por calles locales. Para el pitch conviene usar los casos borde con un clic o puntos sobre Irarrázaval.
