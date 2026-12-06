# El problema: tiempo de respuesta de las emergencias en Santiago

## Por qué importa cada minuto
- **Paro cardiorrespiratorio:** por cada minuto sin desfibrilación, la supervivencia **baja entre 7 % y 10 %** ([Rev. Chilena de Medicina de Urgencia, U. de Chile](https://rcem.uchile.cl/index.php/rcem/article/download/72589/74634); [Manual MSD, RCP en adultos](https://www.msdmanuals.com/es/professional/cuidados-críticos/paro-cardíaco-y-reanimación-cardiopulmonar-rcp/reanimación-cardiopulmonar-rcp-en-adultos)). A los ~10 minutos, la probabilidad es mínima.
- **Incendios:** cada minuto de llegada permite que el fuego se propague. En Ñuñoa ya se ha reportado un carro de bomberos bloqueado a la salida del cuartel que "perdió minutos valiosos" ([Chilevisión](https://www.chilevision.cl/noticias/reportajes/cronicas/perdimos-minutos-valiosos-camioneta-no-dejaba-salir-a-carro-de-bomberos-para-una-emergencia/amp/)).

## Cómo estamos hoy (SAMU, Región Metropolitana)
| Dato | Valor | Fuente |
|---|---|---|
| Meta oficial | Llegar **antes de 8 min** en patologías de riesgo vital / tiempo-dependientes (meta de 90–95 % de los casos) | [DIPRES, indicadores SAMU](https://www.dipres.gob.cl/597/articles-323652_doc_pdf.pdf); [estudio U. Alberto Hurtado](https://personaysociedad.uahurtado.cl/index.php/ps/article/download/443/317) |
| Tiempo promedio de llegada medido (2025) | **16,2 min**, unos 4 min sobre el estándar europeo | [U. de Chile, "Matemáticas que salvan vidas"](https://www.uchile.cl/noticias/209735/matematicas-que-salvan-vidas) |
| Datos 2015 (RM) | 27–35 min | [repositorio U. de los Andes](https://repositorio.uandes.cl/bitstreams/e3af38fd-2a40-4dad-a6df-42e6474844d8/download) |

Es decir, el promedio duplica la meta. La congestión es una de las componentes del tiempo de viaje, junto con el despacho y la disponibilidad de ambulancias.

## Qué se ha hecho en el mundo (prioridad semafórica)
| Caso | Resultado | Fuente |
|---|---|---|
| San José, California (sistema CEVP) | La demora por cruce bajó de 6–8 s a ~1 s, con 5–7 s menos de viaje por cruce | [Ciudad de San José](https://sanjoseca.gov/home/showpublisheddocument/50297/637146099696730000) |
| Fairfax County, Virginia (US-1) | 30–45 s ahorrados por cruce | [USDOT ITS JPO](https://www.itskrs.its.dot.gov/its/benecost.nsf/ID/ed6eebfbdc56ecf4852570ba0075d8d7) |
| Suroeste de Pensilvania | Tiempos de respuesta 14–23 % menores (junto con reprogramación de semáforos) | [USDOT ITS](https://www.itskrs.its.dot.gov/2003-sc00033) |
| Estudio transversal FHWA | Marco de beneficio-costo para prioridad de emergencias | [FHWA (2006)](https://ops-dr.fhwa.dot.gov/publications/fhwahop24019/fhwahop24019.pdf) |

**En Chile** no encontramos un sistema automático de prioridad semafórica para ambulancias en Santiago. En la UOCT de Concepción, el paso de emergencias se da **en forma manual, según el operador de turno**, y se propone automatizarlo con GPS y SCATS ([presentación UOCT](https://gorebiobio.cl/wp-content/uploads/2021/12/5TA-SESION-PRESENTACION-UOCT.pdf)). Santiago ya usa datos de Google Maps/Waze para reprogramar semáforos (proyecto **Green Light**, [blog de Google](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/)), pero no para emergencias.

## Lo que aporta nuestro gemelo
Permite probar **antes de instalar nada** si la prioridad ayuda a la ambulancia **sin trasladar el taco** a las calles transversales, y qué combinación de prioridad + ruta conviene según el nivel de congestión (ver `research/resultados-comparacion.md` y `research/calibracion.md`).
