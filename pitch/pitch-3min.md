# Pitch de 3 minutos

> **LA FRASE:** *La ambulancia de Luis cruza el taco de Ñuñoa en tres minutos, y sin pasar ni un rojo.*

Versión corta de [`pitch.md`](pitch.md), con la misma persona, frase, cifras y demo. De ahí salen también las **fuentes**, el
**plan de demo** (sección C), el **plan B** y las **preguntas del jurado** (sección E): valen igual para esta versión.

- **Persona:** Luis, paro cardíaco en Ñuñoa. Es **ilustrativo** (no es un caso real).
- **Cifras:** [`docs/cifras.md`](../docs/cifras.md), red completa, tiempo total de viaje.
- **Qué se cortó respecto de la de 4 min:** el detalle de OpenStreetMap, el «viernes malo», la cifra de los 10 viajes
  pendientes en saturación (queda solo «un costo pequeño», con el número en la pregunta 3 del jurado) y el tercer paso de
  «qué sigue» (turno SAMU).

---

## A. Guion con tiempos

**Total: 351 palabras ≈ 2:42 a 130 palabras por minuto**; con ~15 s de espera en la demo, 2:57. Lo que va entre
corchetes es una acción, no se dice.

### 1. Problema · 30 s · 64 palabras

En Santiago, la meta del SAMU es llegar en ocho minutos. El promedio medido es de dieciséis. Y en un paro cardíaco, cada
minuto sin reanimación resta entre siete y diez por ciento de probabilidad de sobrevivir.

Piensen en Luis. Paro cardíaco en Ñuñoa, seis de la tarde. En cada rojo, el chofer de su ambulancia elige: esperar, o cruzar y
arriesgar un choque.

### 2. Demo · 70 s + 15 s de espera · 153 palabras

[Pantalla: la app en vivo, red completa al 100 %.]

Esto es Irarrázaval, con sus calles y semáforos reales. Lo que se mueve es nuestro simulador, calculando cada auto en vivo.

[Clic en «Verde anticipado · ambulancia atrapada».]

Pongo el barrio al ciento cincuenta por ciento, y sale la ambulancia hacia Luis.

Miren delante de ella: los semáforos se ponen verdes antes de que llegue. La fila alcanza a vaciarse, y la ambulancia pasa sin
frenar.

Al mismo tiempo corre otra ambulancia sobre una copia exacta de este tráfico. Pero sin nuestra ayuda.

[La ambulancia llega; aparece la comparación.]

Arriba, la de hoy. Abajo, la nuestra.

[Slide 4.]

En doce viajes con este taco: si respeta el rojo, tarda once minutos. La nuestra, tres. Y en hora punta, le ganamos
incluso a la que cruza en rojo. Sin cruzar ninguno.

[Slide 5.]

¿Y el taco se va a otra calle? En hora punta, las colas de las transversales cambian menos de un uno por ciento. En saturación
hay un costo pequeño, y lo mostramos: para eso sirve un gemelo digital.

### 3. El agente · 30 s · 65 palabras

Detrás hay un agente que gestiona los semáforos de la ruta y de las calles vecinas. Ve venir la ambulancia, calcula cuándo llega a cada cruce contando
los autos que tiene delante, y abre el verde justo antes, para que la fila alcance a salir. Apenas pasa, les devuelve el verde a
las demás calles. Por eso el resto del tráfico casi no lo nota.

### 4. Qué sigue · 20 s · 36 palabras

¿Qué sigue? Llevarlo a la UOCT, que ya opera los semáforos desde una central. No es obra civil: es un GPS en la ambulancia y
semáforos conectados. Y calibrarlo con conteos reales en un corredor piloto.

### 5. La frase otra vez · 15 s · 33 palabras

La meta son ocho minutos. Y cada semáforo que la ambulancia no frena, la acerca.

La ambulancia de Luis cruza el taco de Ñuñoa en tres minutos, y sin pasar ni un rojo.

---

## B. Slides

Las mismas 8 slides de [`pitch.md`](pitch.md) (sección B) y la misma presentación ([`presentacion.pptx`](presentacion.pptx); sus notas traen también la versión de 3 min). Cambia solo lo que se dice:

| Slide | Texto en pantalla | Digo (3 min) |
|---|---|---|
| 1 · La meta y la realidad | «La meta: 8 minutos. La realidad: 16.» | La meta, el promedio y el 7–10 % por minuto (sección 1, primer párrafo). |
| 2 · Luis | «Cada rojo: esperar, o arriesgar un choque.» | Quién es Luis y qué decide el chofer (sección 1, segundo párrafo). |
| 3 · En vivo | «Irarrázaval, Ñuñoa · en vivo.» | Transición a la app: «Esto es Irarrázaval…». |
| 4 · El resultado | «3 minutos, no 11.» | Once contra tres, y que en hora punta le ganamos incluso a la que cruza en rojo. |
| 5 · ¿Se traslada el taco? | «Las calles transversales casi no lo notan.» | Menos de 1 % en punta; en saturación, un costo pequeño que mostramos a propósito. |
| 6 · El agente | «Un agente que gestiona los semáforos.» | Qué hace el agente y por qué el momento justo importa (sección 3). |
| 7 · Qué sigue | «Software, no obra civil.» | UOCT y piloto (sección 4). |
| 8 · Cierre | LA FRASE, completa. | El cierre (sección 5). |

---

## C. Plan de demo

El mismo de [`pitch.md`](pitch.md), sección C: red completa, velocidad 5×, demanda al 100 % y el caso «Verde anticipado ·
ambulancia atrapada» corrido una vez antes y reiniciado. Con plan B (video y capturas) y la misma checklist antes de presentar.

En esta versión no hay frase de relleno larga: si la ambulancia tarda en llegar, se repite la idea de la copia exacta del
tráfico («misma hora, mismos autos, misma fila») mientras se espera.

---

## D. Checklist anti-errores

- [x] **No parte presentando al equipo:** el equipo no se nombra en el guion.
- [x] **El guion no se lee de las slides:** la columna «Digo» es distinta del texto en pantalla.
- [x] **No hay sección de tech stack ni tecnicismos:** la tecnología aparece solo dentro de la demo, y el agente se explica por lo que hace.
- [x] **Cero disculpas.**
- [x] **Dura ≤ 3:00:**

  | Sección | Meta | Palabras | Tiempo a 130 ppm |
  |---|---|---|---|
  | Problema | 30 s | 64 | 30 s |
  | Demo | 70 s + 15 s | 153 | 71 s (+ ~15 s de espera) |
  | El agente | 30 s | 65 | 30 s |
  | Qué sigue | 20 s | 36 | 17 s |
  | La frase otra vez | 15 s | 33 | 15 s |
  | **Total** | **180 s** | **351** | **≈ 162 s (2:42) + ~15 s de espera = 2:57** |

  Conteo hecho con un script sobre el texto hablado (sin las acciones entre corchetes). Si en el ensayo pasa de 3:00, se corta
  primero la frase «Lo que se mueve es nuestro simulador…» y después «Y calibrarlo con conteos reales en un corredor piloto».
- [x] **Hay plan B:** el de `pitch.md`, sección C.

---

## E. Preguntas del jurado

Las mismas 6 de [`pitch.md`](pitch.md), sección E (la 6: ¿el agente es inteligencia artificial?). En esta versión importa más la **pregunta 3** (¿el taco se va a otra calle?),
porque el guion dice solo «un costo pequeño» en saturación: el número son unos 10 viajes de fondo más pendientes en 15 minutos,
con la demora y las colas dentro de 1 %. Y la **pregunta 1**: a 150 % no le ganamos a la ambulancia que cruza en rojo.
