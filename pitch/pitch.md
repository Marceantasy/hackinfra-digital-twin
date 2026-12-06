# Pitch de 4 minutos

> **LA FRASE:** *La ambulancia de Luis cruza el taco de Ñuñoa en tres minutos, y sin pasar ni un rojo.*

- **Persona:** Luis sufre un paro cardíaco en Ñuñoa. Es **ilustrativo** (no es un caso real): no encontramos en la prensa chilena
  un caso documentado de una muerte atribuida a una ambulancia atrapada en el tránsito, y no lo inventamos.
- **Gancho:** el estudio de las maratones de EE.UU. ([Jena et al., NEJM 2017](https://pubmed.ncbi.nlm.nih.gov/28402772/);
  [Harvard Medical School](https://hms.harvard.edu/news/marathon-risk-non-runners)). En 11 ciudades, los días de maratón, con
  calles cortadas, el traslado en ambulancia de pacientes con infarto o paro fue 4,4 min más lento (+32 %) y la mortalidad a
  30 días subió de 24,9 % a 28,2 %: unas 3 muertes más por cada 100. Es observacional (asociación, no causa probada).
- **Cada minuto en un paro** resta 7 a 10 % de supervivencia ([Rev. Chilena de Medicina de Urgencia](https://rcem.uchile.cl/index.php/rcem/article/download/72589/74634), en `research/problema.md`).
- **Cifras:** todas salen de [`docs/cifras.md`](../docs/cifras.md) (red completa de Irarrázaval, 12 viajes por celda, mismo
  tráfico para cada estrategia), en **tiempo total de viaje**, tras la corrección de la PR #77.
- **Demo:** red completa (`make demo`).

---

## A. Guion con tiempos

**Total: 483 palabras ≈ 3:43 a 130 palabras por minuto**; con ~15 s de espera en la demo, 3:58. Lo que va entre corchetes es una acción, no se dice.

### 1. Problema · 30 s · 67 palabras

En once ciudades de Estados Unidos, los días de maratón cortan calles. La ambulancia tarda cuatro minutos más en llegar al
hospital. Y de cada cien infartos, mueren tres más. No cambió el médico. Cambió el tráfico.

Ahora piensen en Luis. Paro cardíaco en Ñuñoa, seis de la tarde. La ambulancia viene por Irarrázaval. En cada rojo, el chofer
elige: esperar, o cruzar y arriesgar un choque.

### 2. Demo · 120 s · 223 palabras (+ ~15 s de espera a que llegue la ambulancia)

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

Medido en doce viajes con este nivel de taco: si la ambulancia respeta el rojo, tarda once minutos. La nuestra, tres. Y si se
arriesga a cruzar en rojo, igual llegamos veinte segundos antes. Sin cruzar ninguno.

[Slide 5.]

Ahora, la pregunta del desafío: ¿le pasamos el taco a otra calle? Medimos las calles transversales. En hora punta, sus colas
cambian menos de un uno por ciento. En saturación sí hay un costo: unos treinta autos más quedan sin terminar su viaje en quince
minutos. Lo mostramos igual. Para eso sirve un gemelo digital: para ver el costo antes de instalar nada.

### 3. La parte difícil · 45 s · 89 palabras

Lo difícil fue el cuándo. Si el verde se da cuando la ambulancia llega, es tarde: la fila de adelante sigue ahí, y la ambulancia
frena igual. Si se da un minuto antes, castigamos a la calle transversal por nada.

Entonces estimamos su llegada contando los autos que tiene delante en cada cuadra, y abrimos cada verde justo para vaciar esa
fila.

Y para medirlo sin trampa, escribimos nuestro propio simulador. Cada estrategia corre sobre una copia exacta del mismo tráfico.
Si no, cualquier mejora puede ser pura suerte.

### 4. Qué sigue · 30 s · 63 palabras

¿Qué sigue? Primero, llevarlo a la UOCT, que ya opera los semáforos de Santiago desde una central. Esto no es obra civil: es un
GPS en la ambulancia y semáforos conectados.

Segundo, calibrar con conteos reales y probar un corredor piloto.

Y tercero, pasar de un viaje a un turno completo: cuántas llamadas del SAMU llegan dentro de la meta de ocho minutos.

### 5. La frase otra vez · 15 s · 41 palabras

En un paro, cada minuto le quita a Luis hasta un diez por ciento de probabilidad de vivir.

La ambulancia de Luis cruza el taco de Ñuñoa en tres minutos, y sin pasar ni un rojo.

Somos Marcelo, Conso y Mario.

---

## B. Slides

Fondo oscuro, una sola oración grande por slide. La letra chica (fuentes y referencias) va abajo, en gris.

### Slide 1 · Calles lentas
- **Texto:** «Calles cortadas: 4 minutos más, 3 muertes más de cada 100.» Abajo, chico: *Jena et al., NEJM 2017 · 11 ciudades de
  EE.UU. · pacientes con infarto o paro*.
- **Visual:** dos barras de mortalidad a 30 días: «Día normal: 24,9 %» y «Día de maratón: 28,2 %».
- **Digo:** el estudio contado como historia (sección 1, primer párrafo), sin leer las cifras de la slide.

### Slide 2 · Luis
- **Texto:** «Cada rojo: esperar, o arriesgar un choque.»
- **Visual:** ilustración o foto de una ambulancia con balizas, detenida detrás de una fila frente a un semáforo en rojo.
- **Digo:** quién es Luis y dónde está la ambulancia (sección 1, segundo párrafo).

### Slide 3 · En vivo
- **Texto:** «Irarrázaval, Ñuñoa · en vivo.»
- **Visual:** ninguno: es la transición a la app (o queda de fondo mientras se cambia de pantalla).
- **Digo:** «Esto es Irarrázaval…» y sigo con la demo en la app.

### Slide 4 · El resultado
- **Texto:** «3 minutos, no 11.» Abajo, chico: *contra una ambulancia que respeta el rojo · y 22 s antes que una que cruza en rojo ·
  12 viajes a 150 % de demanda*.
- **Visual:** dos barras horizontales: «Respeta el rojo: 10:44» (larga, gris) y «Con nuestro verde: 2:58» (corta, color de la
  marca). Una tercera barra delgada: «Cruza en rojo: 3:20».
- **Digo:** once contra tres, y que aun contra la ambulancia que se arriesga llegamos antes sin cruzar ningún rojo.

### Slide 5 · ¿Se traslada el taco?
- **Texto:** «Las calles transversales casi no lo notan.»
- **Visual:** tres semáforos de nivel, uno por demanda: 50 % «+0,4 % de cola», 100 % «+0,4 % de cola», 150 % «−0,4 % de cola ·
  30 viajes más pendientes» (el tercero en ámbar).
- **Digo:** que en saturación hay un costo y que lo mostramos a propósito, porque para eso sirve el gemelo.

### Slide 6 · La parte difícil
- **Texto:** «El verde, justo a tiempo.»
- **Visual:** línea de tiempo de un cruce: la fila de autos se vacía (barras que bajan), el verde empieza antes de que llegue el
  ícono de la ambulancia y termina justo después. Debajo, en gris, la versión «verde tarde»: la ambulancia frena detrás de la fila.
- **Digo:** el dilema (tarde o demasiado pronto), cómo lo resolvimos contando los autos delante, y que todo se compara sobre
  copias exactas del tráfico.

### Slide 7 · Qué sigue
- **Texto:** «Software, no obra civil.»
- **Visual:** mapa de Santiago con Irarrázaval resaltado y una línea punteada que sigue hacia otros corredores. Tres íconos
  chicos: central UOCT, conteo de autos, turno SAMU.
- **Digo:** los tres pasos (UOCT, calibración y piloto, turno completo).

### Slide 8 · Cierre
- **Texto:** LA FRASE, completa.
- **Visual:** captura de la app con la ambulancia en verde. Abajo, chico: «Marcelo · Conso · Mario», el link del repo y su QR.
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
5. Revisar cómo se llama la barra de referencia en la comparación. Si la rama de Mario (`base_rojo`) ya está en `main`, la barra
   de arriba es la ambulancia que cruza en rojo; si no, es la ruta de un GPS con tráfico. En los dos casos sirve la frase «la de
   arriba es la de hoy», sin dar la cifra de la pantalla: la cifra que se dice es la de la slide 4.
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
- [ ] Revisado el nombre de la barra de referencia (paso 5 de la preparación).
- [ ] Video de respaldo y capturas a mano.
- [ ] Cargador conectado, notificaciones y Wi-Fi innecesario apagados, brillo al máximo.
- [ ] Slides en modo presentador, con el guion en las notas.
- [ ] Ensayado 2 veces con cronómetro, en menos de 4:00.

---

## D. Checklist anti-errores

- [x] **No parte presentando al equipo:** el equipo aparece en la última línea.
- [x] **El guion no se lee de las slides:** cada slide tiene una oración y lo que se dice es distinto (sección B, «Digo»).
- [x] **No hay sección de tech stack:** la tecnología (OpenStreetMap, simulador propio, copia del estado) solo aparece en la demo
  y en la parte difícil, como parte del relato.
- [x] **Cero disculpas:** el costo en saturación se presenta como un hallazgo del gemelo, no como una excusa.
- [x] **Dura ≤ 4:00:**

  | Sección | Meta | Palabras | Tiempo a 130 ppm |
  |---|---|---|---|
  | Problema | 30 s | 67 | 31 s |
  | Demo | 120 s | 223 | 103 s (+ ~15 s de espera) |
  | La parte difícil | 45 s | 89 | 41 s |
  | Qué sigue | 30 s | 63 | 29 s |
  | La frase otra vez | 15 s | 41 | 19 s |
  | **Total** | **240 s** | **483** | **≈ 223 s (3:43) + ~15 s de espera = 3:58** |

  Conteo hecho con un script sobre el texto hablado (sin las acciones entre corchetes); los años cuentan como una palabra. Si en el ensayo pasa de 4:00, se corta primero la frase «Un viernes malo»
  y después el tercer punto de «Qué sigue».
- [x] **Hay plan B:** video, capturas y frontend sin API (sección C).

---

## E. Preguntas probables del jurado

**1. ¿Once minutos contra tres no es injusto? Las ambulancias cruzan en rojo.**
Sí, once es contra una que respeta el rojo. Contra una que cruza en rojo ganamos 22 s en promedio en saturación (llega peor en 5 de
12 viajes) y 6 s en punta; la ventaja ahí es llegar sin cruzar ningún rojo, y el modelo ni siquiera cuenta el riesgo de choque.

*Para tener a mano:* esa ambulancia frena 8 s en cada rojo antes de cruzar, un `SUPUESTO` sin fuente. Con 4 s la ganancia en
saturación baja a 14 s; con 15 s sube a 27 s (`docs/cifras.md`). Por eso mostramos el rango.

**2. ¿Y en una hora punta normal?**
Ahí la ganancia es chica: 6 s en promedio, y en el viaje típico (la mediana) la ambulancia que cruza en rojo llega antes.
Lo decimos tal cual: el verde anticipado rinde cuando hay filas largas, y siempre evita el cruce en rojo.

**3. ¿El taco se va a otra calle?**
En 50 % y 100 % de demanda, las colas de las transversales cambian menos de 1 %. En saturación hay un costo: unos 30 viajes de
fondo más quedan pendientes en 15 minutos, con la demora media dentro de 1 %.

**4. ¿El estudio de las maratones aplica a Santiago?**
Es de EE.UU. y observacional: muestra asociación, no causa probada. Lo usamos por el orden de magnitud; lo chileno es la meta
del SAMU de 8 minutos y su promedio medido de 16,2 minutos (U. de Chile, 2025, en `research/problema.md`).

**5. ¿Cuánto cuesta y quién lo autoriza?**
No requiere obra civil: un GPS en la ambulancia y semáforos conectados a la central de la UOCT, que depende del MTT y es quien
autoriza. El costo es el siguiente número que vamos a medir; el gemelo sirve para elegir dónde conviene antes de pedir el permiso.
