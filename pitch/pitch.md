# Pitch de 4 minutos

> **LA FRASE:** *La ambulancia de Luis cruza el taco de Ñuñoa en tres minutos, y sin pasar ni un rojo.*

- **Persona:** Luis sufre un paro cardíaco en Ñuñoa. Es **ilustrativo** (no es un caso real): no encontramos en la prensa chilena
  un caso documentado de una muerte atribuida a una ambulancia atrapada en el tránsito, y no lo inventamos.
- **Gancho:** la meta del SAMU es llegar antes de 8 min en casos de riesgo vital ([DIPRES](https://www.dipres.gob.cl/597/articles-323652_doc_pdf.pdf));
  el promedio medido en la RM en 2025 es de 16,2 min ([U. de Chile](https://www.uchile.cl/noticias/209735/matematicas-que-salvan-vidas)).
  Ambos en `research/problema.md`. Ese tiempo incluye despacho y disponibilidad de ambulancias, no solo el tráfico.
- **Cada minuto en un paro** resta 7 a 10 % de supervivencia ([Rev. Chilena de Medicina de Urgencia](https://rcem.uchile.cl/index.php/rcem/article/download/72589/74634), en `research/problema.md`).
- **Cifras:** todas salen de [`docs/cifras.md`](../docs/cifras.md) (red completa de Irarrázaval, 12 viajes por celda, mismo
  tráfico para cada estrategia), en **tiempo total de viaje**, regeneradas en la PR #81 (la referencia que cruza en rojo usa la misma ruta A* que la propuesta).
- **Demo:** red completa (`make demo`).

---

## A. Guion con tiempos

**Total: 486 palabras ≈ 3:44 a 130 palabras por minuto**; con ~15 s de espera en la demo, 3:59. Lo que va entre corchetes es una acción, no se dice.

### 1. Problema · 30 s · 69 palabras

En Santiago, la meta del SAMU es llegar en ocho minutos. El promedio medido es de dieciséis: el doble. Y en un paro
cardíaco, cada minuto sin reanimación resta entre siete y diez por ciento de probabilidad de sobrevivir.

Ahora piensen en Luis. Paro cardíaco en Ñuñoa, seis de la tarde. La ambulancia viene por Irarrázaval. En cada rojo, el chofer
elige: esperar, o cruzar y arriesgar un choque.

### 2. Demo · 120 s · 227 palabras (+ ~15 s de espera a que llegue la ambulancia)

[Pantalla: la app en vivo, red completa al 100 %.]

Esto es Irarrázaval. La red real, sacada de OpenStreetMap: cada calle, cada semáforo, cada pare. Lo que se mueve no es un
video. Es nuestro simulador calculando cada auto, en vivo.

[Clic en «Verde anticipado · ambulancia atrapada».]

Pongo el barrio al ciento cincuenta por ciento. Un viernes malo. Las calles se ponen rojas. Y sale la ambulancia hacia Luis.

Miren delante de ella. Los semáforos se ponen verdes antes de que llegue. No cuando llega: antes. Así la fila alcanza a
vaciarse, y la ambulancia pasa sin frenar.

Mientras tanto, el sistema lanzó otra ambulancia sobre una copia exacta de este mismo tráfico. Mismos autos, misma hora, misma
fila. Pero sin nuestra ayuda.

[La ambulancia llega; aparece la comparación.]

Acá están las dos. La de arriba es la de hoy. La de abajo, la nuestra.

[Slide 4.]

Medido en doce viajes con este nivel de taco: si la ambulancia respeta el rojo, tarda once minutos. La nuestra, tres. Y en hora
punta, llegamos doce segundos antes que una que se arriesga a cruzar en rojo. Sin cruzar ninguno.

[Slide 5.]

Ahora, la pregunta del desafío: ¿le pasamos el taco a otra calle? Medimos las calles transversales. En hora punta, sus colas
cambian menos de un uno por ciento. En saturación sí hay un costo: unos diez autos más quedan sin terminar su viaje en quince
minutos. Lo mostramos igual. Para eso sirve un gemelo digital: para ver el costo antes de instalar nada.

### 3. El agente · 45 s · 94 palabras

Detrás hay un agente que gestiona los semáforos de la ruta y de las calles vecinas.

Ve venir la ambulancia y calcula cuándo llega a cada cruce, contando los autos que tiene delante. Abre el verde justo
antes, para que la fila alcance a salir. Apenas pasa, les devuelve el verde a las demás calles.

Si el verde llega con la ambulancia, es tarde: la fila sigue ahí. Si llega un minuto antes, castiga a la transversal por nada. Busca el momento justo, y por eso el resto del tráfico casi no lo nota.

### 4. Qué sigue · 30 s · 63 palabras

¿Qué sigue? Primero, llevarlo a la UOCT, que ya opera los semáforos de Santiago desde una central. Esto no es obra civil: es un
GPS en la ambulancia y semáforos conectados.

Segundo, calibrar con conteos reales y probar un corredor piloto.

Y tercero, pasar de un viaje a un turno completo: cuántas llamadas del SAMU llegan dentro de la meta de ocho minutos.

### 5. La frase otra vez · 15 s · 33 palabras

La meta son ocho minutos. Y cada semáforo que la ambulancia no frena, la acerca.

La ambulancia de Luis cruza el taco de Ñuñoa en tres minutos, y sin pasar ni un rojo.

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
- **Texto:** «3 minutos, no 11.» Abajo, chico: *contra una ambulancia que respeta el rojo · 12 viajes a 150 % de demanda ·
  en hora punta, 12 s antes que una que cruza en rojo por la misma ruta*.
- **Visual:** dos barras horizontales: «Respeta el rojo: 10:44» (larga, gris) y «Con nuestro verde: 2:58» (corta, color de la
  marca). Sin barra de la ambulancia que cruza en rojo: a 150 % no le ganamos (ver pregunta 1).
- **Digo:** once contra tres, y que en hora punta le ganamos incluso a la ambulancia que se arriesga, sin cruzar ningún rojo.

### Slide 5 · ¿Se traslada el taco?
- **Texto:** «Las calles transversales casi no lo notan.»
- **Visual:** tres semáforos de nivel, uno por demanda: 50 % «+0,3 % de cola», 100 % «+0,3 % de cola», 150 % «−0,2 % de cola ·
  10 viajes más pendientes» (el tercero en ámbar).
- **Digo:** que en saturación hay un costo y que lo mostramos a propósito, porque para eso sirve el gemelo.

### Slide 6 · El agente
- **Texto:** «Un agente que gestiona los semáforos.» Debajo: «Coordina los semáforos de la ruta y de las calles vecinas: le abre
  paso a la ambulancia y mantiene en movimiento el tráfico del barrio.»
- **Visual:** tres pasos con ícono: «Ve venir la ambulancia» (calcula cuándo llega a cada cruce) · «Abre el verde justo antes»
  (en la ruta y en las calles vecinas llenas, para que la fila alcance a salir) · «Devuelve el verde apenas pasa» (las demás
  calles casi no lo notan).
- **Digo:** qué hace el agente y por qué el momento justo importa (sección 3), sin términos técnicos.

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
3. Velocidad en **5×**, para que el viaje de 1,5 km dure unos 40 s de reloj. Demanda al **100 %** de inicio.
4. Correr el caso **«Verde anticipado · ambulancia atrapada»** una vez completo, para confirmar que llega y aparece la comparación.
   Después, **«Reiniciar simulación»**.
5. La barra de referencia en la comparación es la ambulancia que cruza en rojo por la misma ruta (`base_rojo`, PR #81). En
   el caso de la demo, con la semilla 42, la nuestra llega 16 s antes (138 s → 122 s, `docs/cifras.md`). Se dice «la de arriba
   es la de hoy», sin leer la cifra de la pantalla: la cifra que se dice es la de la slide 4.
6. Tener abierta en otra pestaña la hoja de resultados `docs/pitch-anticipada.html`, por si un juez pide el detalle.

### Pasos en vivo (nada se escribe; todo es un clic)
| # | Acción | Qué se ve | Frase del guion |
|---|---|---|---|
| 1 | Mostrar el mapa al 100 % | Calles con flujo, semáforos, reloj que avanza | «Esto es Irarrázaval…» |
| 2 | Clic en «Verde anticipado · ambulancia atrapada» | La demanda sube a 150 % y sale la ambulancia | «Pongo el barrio al ciento cincuenta…» |
| 3 | Señalar delante de la ambulancia | Semáforos que pasan a verde antes de que llegue | «Miren delante de ella…» |
| 4 | Esperar la llegada | Tarjeta comparativa con las dos barras | «Acá están las dos…» |
| 5 | Pasar a la slide 4 y luego a la 5 | Cifras del barrido | «Medido en doce viajes…» |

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
- [ ] El caso «Verde anticipado · ambulancia atrapada» se corrió una vez y la simulación quedó limpia.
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
  solo en la demo, y el agente se explica por lo que hace (ve venir la ambulancia, abre el verde justo antes, lo devuelve apenas pasa).
- [x] **Cero disculpas:** el costo en saturación se presenta como un hallazgo del gemelo, no como una excusa.
- [x] **Dura ≤ 4:00:**

  | Sección | Meta | Palabras | Tiempo a 130 ppm |
  |---|---|---|---|
  | Problema | 30 s | 69 | 32 s |
  | Demo | 120 s | 227 | 105 s (+ ~15 s de espera) |
  | El agente | 45 s | 94 | 43 s |
  | Qué sigue | 30 s | 63 | 29 s |
  | La frase otra vez | 15 s | 33 | 15 s |
  | **Total** | **240 s** | **486** | **≈ 224 s (3:44) + ~15 s de espera = 3:59** |

  Conteo hecho con un script sobre el texto hablado (sin las acciones entre corchetes); los años cuentan como una palabra. Si en el ensayo pasa de 4:00, se corta primero la frase «Un viernes malo»
  y después el tercer punto de «Qué sigue».
- [x] **Hay plan B:** video, capturas y frontend sin API (sección C).
- [x] **Presentación:** [`presentacion.pptx`](presentacion.pptx), con la paleta de la app y este guion en las notas del orador.

---

## E. Preguntas probables del jurado

**1. ¿Once minutos contra tres no es injusto? Las ambulancias cruzan en rojo.**
Sí, once es contra una que respeta el rojo. Contra una que cruza en rojo por la misma ruta ganamos 12 s en punta y 15 s con poca
demanda, sin perder en ningún viaje. En saturación no: llegamos 7 s después en promedio (peor en 3 de 12 viajes). Ahí la ventaja
es no cruzar ningún rojo, algo que el modelo no valora porque no cuenta el riesgo de choque.

*Para tener a mano:* esa ambulancia frena 8 s en cada rojo antes de cruzar, un `SUPUESTO` sin fuente. Con 4 s la ganancia en
punta baja a 6 s; con 15 s sube a 14 s. En saturación perdemos con las tres pausas (+4 a +11 s), y con 24 viajes la diferencia
crece a +31 s (`docs/cifras.md`). Por eso mostramos el rango.

**2. ¿Y en una hora punta normal?**
Contra la que cruza en rojo por la misma ruta, llegamos 12 s antes, y en ninguno de los 12 viajes llegamos peor. Contra la que
respeta el rojo, 67 s antes (3:46 → 2:39).

**3. ¿El taco se va a otra calle?**
En 50 % y 100 % de demanda, las colas de las transversales cambian menos de 1 %. En saturación hay un costo: unos 10 viajes de
fondo más quedan pendientes en 15 minutos, con la demora y las colas dentro de 1 %.

**4. ¿Cuánto de esos 16 minutos es tráfico?**
No lo sabemos con precisión: el tiempo suma despacho, disponibilidad de ambulancias y viaje. Nuestro gemelo mide justo la parte
del viaje, cruce a cruce, y cuánto se puede recuperar sin pasarle el taco a otra calle.

**5. ¿Cuánto cuesta y quién lo autoriza?**
No requiere obra civil: un GPS en la ambulancia y semáforos conectados a la central de la UOCT, que depende del MTT y es quien
autoriza. El costo es el siguiente número que vamos a medir; el gemelo sirve para elegir dónde conviene antes de pedir el permiso.

**6. ¿El agente es inteligencia artificial?**
Es un agente que decide solo, con una regla que calcula el momento justo para cada semáforo de la ruta. Probamos también una
versión que decide con un modelo de IA (Velum Labs, opción «Agente IA» en la app): rinde igual que la regla, así que en la demo
usamos la regla, que responde al instante. Y siempre con límites: un verde adelantado tiene un tiempo máximo y nunca se le quita
el verde a la calle por donde va la ambulancia.
