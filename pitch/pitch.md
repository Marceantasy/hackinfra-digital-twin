# ClearCancha · Pitch de 4 minutos

> **LA FRASE:** *La ambulancia de Luis cruza el taco de Ñuñoa en menos de tres minutos, y sin pasar ni un rojo.*

- **Persona:** Luis sufre un paro cardíaco en Ñuñoa. Es **ilustrativo** (no es un caso real): no encontramos en la prensa chilena
  un caso documentado de una muerte atribuida a una ambulancia atrapada en el tránsito, y no lo inventamos.
- **Gancho:** la meta del SAMU es llegar antes de 8 min en casos de riesgo vital ([DIPRES](https://www.dipres.gob.cl/597/articles-323652_doc_pdf.pdf));
  el promedio medido en la RM en 2025 es de 16,2 min ([U. de Chile](https://www.uchile.cl/noticias/209735/matematicas-que-salvan-vidas)).
  Ambos en `research/problema.md`. Ese tiempo incluye despacho y disponibilidad de ambulancias, no solo el tráfico.
- **Cada minuto en un paro** resta 7 a 10 % de supervivencia ([Rev. Chilena de Medicina de Urgencia](https://rcem.uchile.cl/index.php/rcem/article/download/72589/74634), en `research/problema.md`).
- **Cifras:** todas salen de [`docs/cifras.md`](../docs/cifras.md) (red completa de Irarrázaval, 36 viajes por celda, mismo
  tráfico para cada estrategia), en **tiempo total de viaje**, regeneradas en la PR #85 (propuesta `vaciado_adaptativo`, decisión 0029; la referencia que cruza en rojo es un GPS con tráfico).
- **Demo:** red completa (`make demo`).

---

## A. Guion con tiempos

**Total: 484 palabras ≈ 3:43 a 130 palabras por minuto**; con ~15 s de espera en la demo, 3:58. Lo que va entre corchetes es una acción, no se dice.

### 1. Problema · 30 s · 69 palabras

En Santiago, la meta del SAMU es llegar en ocho minutos. El promedio medido es de dieciséis: el doble. Y en un paro
cardíaco, cada minuto sin reanimación resta entre siete y diez por ciento de probabilidad de sobrevivir.

Ahora piensen en Luis. Paro cardíaco en Ñuñoa, seis de la tarde. La ambulancia viene por Irarrázaval. En cada rojo, el chofer
elige: esperar, o cruzar y arriesgar un choque.

### 2. Demo · 120 s · 229 palabras (+ ~15 s de espera a que llegue la ambulancia)

[Pantalla: la app en vivo, red completa al 100 %.]

Esto es Irarrázaval. La red real, sacada de OpenStreetMap: cada calle, cada semáforo, cada pare. Lo que se mueve no es un
video. Es nuestro simulador calculando cada auto, en vivo.

[Clic en «Verde anticipado · filas en la ruta».]

Es la hora punta de verdad, con filas en cada semáforo del camino. Y sale la ambulancia hacia Luis.

Miren delante de ella. Los semáforos se ponen verdes antes de que llegue. No cuando llega: antes. Así la fila alcanza a
vaciarse, y la ambulancia pasa sin frenar.

Mientras tanto, el sistema lanzó otra ambulancia sobre una copia exacta de este mismo tráfico. Mismos autos, misma hora, misma
fila. Pero sin nuestra ayuda.

[La ambulancia llega; aparece la comparación.]

Acá están las dos. La de arriba es la de hoy. La de abajo, la nuestra.

[Slide 4.]

Y con el barrio saturado: si la ambulancia respeta el rojo, tarda más de diez minutos. La
nuestra, menos de dos y medio. Y llegamos antes incluso que una que se arriesga a cruzar en rojo: medio minuto antes. Sin
cruzar ninguno.

[Slide 5.]

Ahora, la pregunta del desafío: ¿le pasamos el taco a otra calle? No. El resto del tráfico no empeora: su demora incluso baja
un poco, y en saturación quedan seis viajes menos sin terminar. Las calles transversales sí cargan algo más, hasta un cuatro por
ciento en hora punta, y lo mostramos igual. Para eso sirve un gemelo digital: para ver el costo antes de instalar nada.

### 3. El agente · 45 s · 86 palabras

Detrás hay un agente que gestiona los semáforos de la ruta.

El tráfico nunca se comporta igual, así que el agente no sigue un plan fijo. Estima cuándo va a llegar la ambulancia a cada
semáforo y cuántos autos tiene delante, y agenda cada verde según eso. En cada cuadra vuelve a calcular, y mientras más lejos e
incierta es la llegada, más margen deja.

Si el verde normal ya alcanza, no le corta el turno a nadie. Por eso el resto del tráfico no empeora.

### 4. Qué sigue · 30 s · 63 palabras

¿Qué sigue? Primero, llevarlo a la UOCT, que ya opera los semáforos de Santiago desde una central. Esto no es obra civil: es un
GPS en la ambulancia y semáforos conectados.

Segundo, calibrar con conteos reales y probar un corredor piloto.

Y tercero, pasar de un viaje a un turno completo: cuántas llamadas del SAMU llegan dentro de la meta de ocho minutos.

### 5. La frase otra vez · 15 s · 37 palabras

La meta son ocho minutos. Y cada semáforo que la ambulancia no frena, la acerca.

La ambulancia de Luis cruza el taco de Ñuñoa en menos de tres minutos, y sin pasar ni un rojo.

Somos ClearCancha.

---

## B. Slides

Fondo oscuro, una sola oración grande por slide. La letra chica (fuentes y referencias) va abajo, en gris.

### Slide 1 · La meta y la realidad
- **Texto:** «La meta: 8 minutos. La realidad: 16.» Abajo, chico: *SAMU, Región Metropolitana · meta DIPRES · promedio medido,
  U. de Chile, 2025*.
- **Visual:** dos barras horizontales: «Meta: 8 min» (corta) y «Promedio: 16,2 min» (el doble de largo, en rojo).
- **Digo:** la meta, el promedio y lo que pesa cada minuto en un paro (sección 1, primer párrafo), sin leer las cifras de la slide.

### Slide 2 · Luis
- **Texto:** «Cada rojo: esperar, o arriesgar un choque.»
- **Visual:** ilustración o foto de una ambulancia con balizas, detenida detrás de una fila frente a un semáforo en rojo.
- **Digo:** quién es Luis y dónde está la ambulancia (sección 1, segundo párrafo).

### Slide 3 · En vivo
- **Texto:** «Irarrázaval, Ñuñoa · en vivo.»
- **Visual:** ninguno: es la transición a la app (o queda de fondo mientras se cambia de pantalla).
- **Digo:** «Esto es Irarrázaval…» y sigo con la demo en la app.

### Slide 4 · El resultado
- **Texto:** «2:22, no 10:34.» Abajo, chico: *tiempo total a 150 % de demanda, 36 viajes, mismo tráfico · en hora punta,
  25 s antes que una que cruza en rojo guiada por un GPS con tráfico*.
- **Visual:** tres barras: «Respeta el rojo: 10:34» (larga, gris), «Cruza en rojo: 2:52» (delgada) y «Con nuestro verde: 2:22»
  (color de la marca).
- **Digo:** más de diez minutos contra menos de dos y medio, y que le ganamos incluso a la ambulancia que se arriesga, sin
  cruzar ningún rojo.

### Slide 5 · ¿Se traslada el taco?
- **Texto:** «El resto del tráfico no empeora.»
- **Visual:** tres semáforos, uno por demanda, con la demora del resto del tráfico: 50 % «−0,4 %», 100 % «−1,4 %», 150 %
  «−0,2 % · 6 viajes menos pendientes». Debajo, la cola de las transversales: +1,3 % / +3,7 % / −0,6 %.
- **Digo:** que el resto del tráfico no empeora y que las transversales cargan algo más en punta, y que lo mostramos a propósito.

### Slide 6 · El agente
- **Texto:** «Un agente que gestiona los semáforos.» Debajo: «El tráfico nunca es igual: el agente gestiona los semáforos de la
  ruta y vuelve a calcular en cada cuadra, con más margen mientras más incierta es la llegada.»
- **Visual:** un ciclo de tres pasos con ícono: «Observa» (cuándo llega la ambulancia a cada semáforo y cuántos autos tiene
  delante) · «Decide» (cuándo dar el verde en cada semáforo; si el verde normal alcanza, no interviene) · «Se reajusta» (en cada
  cuadra, con más margen mientras más lejos está; si un verde no sirve, lo suelta).
- **Digo:** qué hace el agente y cómo se reajusta al tráfico (sección 3), sin términos técnicos.

### Slide 7 · Qué sigue
- **Texto:** «Software, no obra civil.»
- **Visual:** mapa de Santiago con Irarrázaval resaltado y una línea punteada que sigue hacia otros corredores. Tres íconos
  chicos: central UOCT, conteo de autos, turno SAMU.
- **Digo:** los tres pasos (UOCT, calibración y piloto, turno completo).

### Slide 8 · Cierre
- **Texto:** LA FRASE, completa.
- **Visual:** captura de la app con la ambulancia en verde. Abajo, chico: «Marcelo · Agustín · Mario», el link del repo y su QR.
- **Digo:** el cierre (sección 5).

---

## C. Plan de demo

### Preparación (antes de entrar a la sala)
1. `git pull` en `main` (con el tag `v1-demo` si ya existe) y levantar la **red completa**:
   - Mac/Linux: `make demo` · Windows: `powershell -ExecutionPolicy Bypass -File scripts\demo.ps1`.
   - Debe abrir en http://localhost:5173 con el indicador **«Simulación en tiempo real»**, no «Sin conexión · simulación grabada».
2. Navegador en pantalla completa, zoom en Irarrázaval, panel lateral visible. Sin otras pestañas ni notificaciones.
3. Velocidad en **5×**, para que el viaje de 2,7 km dure unos 40 s de reloj. Demanda al **100 %** de inicio.
4. Correr el caso **«Verde anticipado · filas en la ruta»** una vez completo, para confirmar que llega y aparece la comparación.
   Después, **«Reiniciar simulación»**.
5. La barra de referencia en la comparación es la ambulancia que cruza en rojo guiada por un GPS con tráfico (`base_rojo`). En
   el caso de la demo, con la semilla 42, la nuestra llega 50 s antes (255 s → 205 s, `docs/cifras.md`). **No usar «ambulancia
   atrapada»:** con la semilla 42 la nuestra llega 49 s peor. Se dice «la de arriba es la de hoy», sin leer la cifra de la
   pantalla: la cifra que se dice es la de la slide 4.
6. Tener abierta en otra pestaña la hoja de resultados `docs/pitch-anticipada.html`, por si un juez pide el detalle.

### Pasos en vivo (nada se escribe; todo es un clic)
| # | Acción | Qué se ve | Frase del guion |
|---|---|---|---|
| 1 | Mostrar el mapa al 100 % | Calles con flujo, semáforos, reloj que avanza | «Esto es Irarrázaval…» |
| 2 | Clic en «Verde anticipado · filas en la ruta» | La demanda queda en 100 % y sale la ambulancia | «Es la hora punta de verdad…» |
| 3 | Señalar delante de la ambulancia | Semáforos que pasan a verde antes de que llegue | «Miren delante de ella…» |
| 4 | Esperar la llegada | Tarjeta comparativa con las dos barras | «Acá están las dos…» |
| 5 | Pasar a la slide 4 y luego a la 5 | Cifras del barrido | «Y con el barrio saturado…» |

Si el viaje se demora, se rellena con la frase de la copia exacta del tráfico. No se espera en silencio.

### Plan B
- **Video de respaldo** (tarea del ROADMAP «Grabar el video de respaldo»): grabar los pasos 1 a 4 con la red completa y dejarlo
  en el escritorio y en el pendrive. Si la app no carga en 10 s, se pone el video y se dice el mismo guion, sin comentar el cambio.
- **Capturas:** `docs/img/demo-100-emergencias.png` y una captura de la tarjeta comparativa del ensayo, ya puestas como slides
  ocultas detrás de la slide 3.
- **Sin API:** el frontend solo (`cd app && npm run dev`) despacha en el navegador con la ruta real del recorte. Es el último
  recurso: muestra la ambulancia, pero no la comparación medida.

### Checklist antes de presentar
- [ ] La demo corre en el computador que se va a usar, con la red completa y «Simulación en tiempo real».
- [ ] El caso «Verde anticipado · filas en la ruta» se corrió una vez y la simulación quedó limpia.
- [ ] Velocidad en 5× y demanda al 100 %.
- [ ] Revisado que la comparación muestre la ambulancia que cruza en rojo como referencia (paso 5 de la preparación).
- [ ] Video de respaldo y capturas a mano.
- [ ] Cargador conectado, notificaciones y Wi-Fi innecesario apagados, brillo al máximo.
- [ ] Slides en modo presentador, con el guion en las notas.
- [ ] Ensayado 2 veces con cronómetro, en menos de 4:00.

---

## D. Checklist anti-errores

- [x] **No parte presentando al equipo:** el equipo no se nombra en el guion; los nombres van solo en la letra chica de la slide 8.
- [x] **El guion no se lee de las slides:** cada slide tiene una oración y lo que se dice es distinto (sección B, «Digo»).
- [x] **No hay sección de tech stack ni tecnicismos:** la tecnología (OpenStreetMap, simulador propio, copia del tráfico) aparece
  solo en la demo, y el agente se explica por lo que hace (observa el tráfico, decide qué semáforos cambiar y se reajusta).
- [x] **Cero disculpas:** el costo en saturación se presenta como un hallazgo del gemelo, no como una excusa.
- [x] **Dura ≤ 4:00:**

  | Sección | Meta | Palabras | Tiempo a 130 ppm |
  |---|---|---|---|
  | Problema | 30 s | 69 | 32 s |
  | Demo | 120 s | 229 | 106 s (+ ~15 s de espera) |
  | El agente | 45 s | 86 | 40 s |
  | Qué sigue | 30 s | 63 | 29 s |
  | La frase otra vez | 15 s | 37 | 17 s |
  | **Total** | **240 s** | **484** | **≈ 223 s (3:43) + ~15 s de espera = 3:58** |

  Conteo hecho con un script sobre el texto hablado (sin las acciones entre corchetes); los años cuentan como una palabra. Si en el ensayo pasa de 4:00, se corta primero «con filas en cada semáforo del camino»
  y después el tercer punto de «Qué sigue».
- [x] **Hay plan B:** video, capturas y frontend sin API (sección C).
- [x] **Presentación:** [`presentacion.pptx`](presentacion.pptx), con la paleta de la app y este guion en las notas del orador.

---

## E. Preguntas probables del jurado

**1. ¿Diez minutos contra dos y medio no es injusto? Las ambulancias cruzan en rojo.**
Sí, diez es contra una que respeta el rojo. Contra una que cruza en rojo guiada por un GPS con tráfico ganamos 28 s con poca
demanda, 25 s en punta y 29 s en saturación (−16 % a −18 %); solo en saturación llegamos peor en 3 de 36 viajes. Y sin cruzar
ningún rojo, algo que el modelo ni siquiera valora porque no cuenta el riesgo de choque.

*Para tener a mano:* esa ambulancia frena 8 s en cada rojo antes de cruzar, un `SUPUESTO` sin fuente. Con 4 s ganamos 21 a 23 s;
con 15 s, 30 a 35 s (`docs/cifras.md`). Ganamos con las tres pausas y las tres demandas.

**2. ¿Y en una hora punta normal?**
Contra la que cruza en rojo, llegamos 25 s antes (2:36 → 2:11), y en ninguno de los 36 viajes llegamos peor. Contra la que
respeta el rojo, 84 s antes (3:36 → 2:11).

**3. ¿El taco se va a otra calle?**
No: la demora del resto del tráfico baja entre 0,2 % y 1,4 %, y en saturación quedan unos 6 viajes de fondo menos pendientes en
15 minutos. Las colas de las transversales suben hasta 3,7 % en punta (+0,9 autos de cola máxima).

**4. ¿Cuánto de esos 16 minutos es tráfico?**
No lo sabemos con precisión: el tiempo suma despacho, disponibilidad de ambulancias y viaje. Nuestro gemelo mide justo la parte
del viaje, cruce a cruce, y cuánto se puede recuperar sin pasarle el taco a otra calle.

**5. ¿Cuánto cuesta y quién lo autoriza?**
No requiere obra civil: un GPS en la ambulancia y semáforos conectados a la central de la UOCT, que depende del MTT y es quien
autoriza. El costo es el siguiente número que vamos a medir; el gemelo sirve para elegir dónde conviene antes de pedir el permiso.

**6. ¿El agente es inteligencia artificial?**
Es un agente que decide solo, con una regla: estima la llegada y la fila en cada semáforo y vuelve a calcular en cada cuadra.
Probamos también una versión que decide con un modelo de IA (Velum Labs, opción «Agente IA» en la app) sobre otra estrategia: no
mejora a la regla, así que la propuesta usa la regla. Y siempre con límites: la fase en curso conserva al menos 7 s de verde, un
verde que no logra pasar a la ambulancia se suelta al minuto y ninguno dura más de 5 minutos.
