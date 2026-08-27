# El marco de análisis

Cosechar es la parte fácil y la que cualquiera puede copiar. Esto es lo que hace que el informe valga algo.

Índice: §1 normalizar · §2 hooks · §3 estructura · §4 avatar · §5 oferta · §6 ángulos · §7 periodicidad · §8 embudo · §9 veredicto · §10 errores.

---

## 1. Normalizar el rendimiento

**Las views absolutas mienten.** Premian a lo antiguo (lleva años acumulando) y a lo publicado cuando la cuenta ya era grande. Si ordenas un perfil por views, te sale su historia, no su estrategia. Y tú quieres saber **qué les funciona ahora**.

El arreglo:

```
indice(pieza) = views(pieza) / mediana(views de las 10 piezas vecinas
                                       en el tiempo, mismo formato, misma plataforma)
```

Vecinas en el tiempo: las 5 anteriores y las 5 posteriores. Así el denominador se mueve con el tamaño de la cuenta y el índice mide **desviación respecto al momento**, que es lo único comparable.

Mediana y no media: un solo viral de 4 M infla la media y deja al resto en 0,3.

Lectura:

| Índice | Qué es |
|---|---|
| ≥ 4,0 | Viral. Investígalo pieza a pieza |
| 2,5 – 4,0 | Outlier. **Aquí está la señal.** Repetible y todavía explicable |
| 0,8 – 2,5 | Su suelo normal. Define su formato base |
| < 0,5 | Fracaso. Igual de informativo: mira qué probaron y abandonaron |
| > 25 | **Sospechoso.** No es rendimiento orgánico |

**Un índice de tres cifras no es un hallazgo, es una alarma.** Casi siempre significa una de dos cosas: el vídeo se empujó con publicidad de pago, o es una pieza de otra época de la cuenta que quedó descolgada del resto. Los scripts lo marcan `anomalo` y lo sacan del recuento de outliers. Compruébalo antes de citarlo: si un canal que promedia mil views tiene uno de dos millones, lo que estás mirando es una campaña, no un hook.

**Nunca cruces formatos.** Un carrusel y un reel no compiten por la misma métrica: IG cuenta views de reel a los 3 segundos y de carrusel casi no cuenta nada. Comparar un short de YT con un vídeo de 20 minutos es lo mismo. Rankings separados, siempre.

**Cuando no hay views**, usa engagement: `er = (likes + comments) / seguidores`, y dilo en el informe. Es peor métrica —depende del alcance que no ves— pero es honesta si la etiquetas.

**Piezas con menos de 72 horas van marcadas.** Todavía están acumulando; su índice no significa nada aún.

---

## 2. La anatomía del hook

Los primeros 3 segundos son el 80% del resultado. Tres capas que hay que leer por separado porque **suelen decir cosas distintas a propósito**:

1. **Lo que se oye** — primeras palabras de la transcripción
2. **Lo que se lee** — texto en pantalla del frame de 0,0 s y 0,8 s
3. **Lo que se ve** — qué hay en el encuadre antes de que hable nadie

La tensión entre las tres capas *es* el hook. "Dejé mi trabajo" en pantalla mientras la voz cuenta otra cosa y de fondo se ve una oficina vacía: tres ganchos en un segundo. Si las tres capas dicen lo mismo, el hook es plano — anótalo, porque suele correlacionar con índice bajo.

### Taxonomía

Clasifica cada pieza en uno (a veces dos):

| Tipo | Forma | Ejemplo |
|---|---|---|
| `callout-avatar` | Nombra a quién le habla | "Si eres coach y facturas menos de 5k…" |
| `resultado-numero` | Cifra concreta y plazo | "De 0 a 40.000 € en 90 días" |
| `contra-consenso` | Niega lo que todos dicen | "Deja de publicar todos los días" |
| `pregunta-espejo` | Pregunta que duele | "¿Por qué nadie te dijo que…?" |
| `demostracion` | El resultado se ve antes de oírse | Pantalla del dashboard, después habla |
| `loop-abierto` | Promete pago diferido | "Espera al final, esto lo cambia todo" |
| `autoridad-prestada` | Se apoya en un tercero | "Un cliente de X me dijo…" |
| `confesion` | Vulnerabilidad / error propio | "Casi quiebro por esto" |

Luego agrega: **índice medio por tipo de hook, con el número de piezas de cada uno.** Esa tabla es la conclusión más accionable del informe entero. Ojo: un tipo con `n=1` y un índice de 5,0 no es un patrón, es un accidente. Exige `n ≥ 3` antes de llamarlo patrón, y si no llega, dilo.

---

## 3. La estructura del vídeo

Trocea cada transcripción en beats y mide **segundos por beat**:

`hook` → `problema` → `mecanismo` → `prueba` → `oferta` → `cta`

Lo interesante no es la estructura: es **la diferencia entre ganadores y perdedores**. Preguntas que casi siempre dan algo:

- ¿Cuánto tardan en llegar al mecanismo? (los ganadores casi siempre antes)
- ¿Los ganadores tienen CTA o no lo tienen? (a menudo no lo tienen)
- ¿La prueba es dinero, tiempo, estética o estatus? ¿Cambia entre orgánico y ads?
- ¿Cuánto dura el vídeo mediano ganador vs. el mediano perdedor?

Y el ritmo de montaje: cortes por minuto sacados de los frames de escena. Un salto de 12 a 40 cortes/min entre lo viejo y lo nuevo es un cambio de estrategia visible.

---

## 4. El avatar

Cinco lentes. Cada una da señal por separado; se cruzan al final.

1. **A quién nombran explícitamente.** Busca "si eres", "para ti que", "cuando llevas X años". Es lo más literal y lo más ignorado.
2. **Qué objeciones desactivan.** Se defiende lo que duele. Si el 60% de los vídeos empieza justificando el precio, el avatar es sensible al precio. Objeciones típicas: dinero, tiempo, "ya lo probé", "no soy técnico", "mi caso es distinto".
3. **Qué dolor nombran en primera persona.** Lo que ponen en boca del espectador es lo que creen que le pasa.
4. **Qué prueba eligen.** Dinero, tiempo libre, estética, estatus, alivio. Un avatar que compra estatus recibe capturas de facturación; uno que compra alivio recibe testimonios de tranquilidad.
5. **Vocabulario y jerga.** El nivel técnico del lenguaje marca el nivel de sofisticación del comprador con una precisión sorprendente.

**Señales externas que confirman o desmienten:** países e idiomas de los anuncios, precio (o su ausencia), campos del formulario —"facturación mensual" en un form es una declaración de avatar—, y quién comenta y qué pregunta.

### Cuando hay dos avatares

Es lo normal en cuanto alguien escala. Típicamente: un avatar **de contenido** (amplio, entra por el orgánico) y otro **de compra** (estrecho, es quien paga). O dos productos: B2C barato y B2B caro.

**No los promedies.** Un avatar promedio es un avatar que no existe, y ese error invalida el informe entero. Si ves dos, van dos, con su peso y su evidencia, y se explica cómo se reparten el embudo. Casi siempre el orgánico es la red ancha y los ads son el arpón.

---

## 5. La oferta

Casi nunca está en los reels. Está en la landing, en el VSL y en el formulario. Ocho campos:

| Campo | Dónde mirar |
|---|---|
| Producto | Qué recibes literalmente |
| Promesa | Resultado + plazo. Si no hay plazo, la promesa es débil |
| Mecanismo | El "cómo" con nombre propio — "el método de los 3 filtros". Es su foso |
| Formato | Curso, cohorte, 1a1, comunidad, software, servicio |
| Precio y ancla | El ancla suele ser un "valor de 4.000 €" tachado |
| Garantía | Devolución, resultados, "o trabajo gratis" |
| Urgencia | Plazas, fecha, precio que sube. ¿Es real o un contador que se reinicia? |
| Bonus | El *stack* de bonus dice qué objeciones les preocupan más |

**Lo que no dicen también es dato.** Sin precio = venta por llamada = ticket alto. Sin garantía en un ticket alto = confían en el filtro de la llamada. Sin testimonios = producto nuevo o resultados flojos.

**Recarga el contador de urgencia.** Abre la página en incógnito o borra el `localStorage`: si el contador vuelve a empezar, la escasez es falsa, y eso va en el informe.

---

## 6. Los ángulos

Un ángulo es el eje narrativo: no *qué* venden sino *desde dónde* lo justifican. "Ahorra tiempo", "deja de depender de clientes", "hazlo sin equipo", "lo que hacen los que ya lo consiguieron".

Método: agrupa las piezas por ángulo, calcula el índice medio de cada grupo y ordena. Compara luego los ángulos del orgánico con los de los ads: **cuando divergen, es la información más valiosa del informe.** Suele significar que el orgánico construye audiencia con un ángulo aspiracional y los ads convierten con otro más doloroso. O que probaron el ángulo del orgánico en pago y no funcionó.

---

## 7. La periodicidad

- **Cadencia por formato**, publicaciones/semana, últimas 12 semanas. Y la tendencia: ¿aceleran o se apagan?
- **Heatmap 7×24** día × hora. Suele delatar programación automática (todo a las 9:00 clavadas) frente a publicación manual.
- **Huecos.** Tres semanas en silencio es una historia: vacaciones, lanzamiento, o abandono.
- **¿Correlaciona la cadencia con el rendimiento?** Muchas veces no, y eso también es una conclusión útil para el usuario.

En publicidad la periodicidad se lee distinta:

- **Anuncios nuevos por semana** = ritmo de testeo. Diez a la semana es una operación con equipo creativo detrás.
- **Vida mediana de un anuncio** = velocidad con la que matan lo que no funciona.
- **Los que llevan 45+ días vivos son los ganadores.** Es el dato más limpio de toda la Ads Library: nadie paga por un anuncio que pierde dinero. Ordena por ahí y estudia esos, no los últimos.
- **Solapamiento** entre creativos del mismo grupo: si diez variantes arrancaron el mismo día, están escalando un ganador, no testeando.

---

## 8. El embudo

Arquetipos frecuentes. Nombrar el arquetipo orienta todo lo demás:

| Arquetipo | Forma | Ticket |
|---|---|---|
| `directo-checkout` | Anuncio → producto → pago | Bajo |
| `lead-magnet-email` | Contenido → PDF/clase gratis → secuencia → oferta | Medio |
| `vsl-aplicacion-llamada` | Ad → VSL → formulario → calendario → llamada | Alto |
| `dm-automation` | Reel → "comenta X" → DM automático → link | Bajo/medio |
| `webinar-reto` | Registro → evento en directo → oferta al final | Medio/alto |
| `comunidad-primero` | Gratis a Skool/Discord → venta dentro | Variable |

Casi nadie tiene uno solo. Lo normal es dos en paralelo: orgánico → DM → low ticket, y ads → VSL → llamada. **Dibuja los dos.**

En cada nodo importa: cuántos campos pide (cada campo es fricción deliberada), si hay precio, qué píxeles cargan, y si el CTA promete el siguiente paso o lo esconde.

Detalle que se escapa: **la fricción es el filtro.** Un formulario que pregunta facturación mensual antes del calendario está descartando gente a propósito. Eso te dice el precio aunque no lo veas.

---

## 9. El veredicto

Tres bloques, cortos, cada uno con evidencia:

- **Qué robar** — lo que funciona y es transferible. Con el porqué, no solo el qué.
- **Qué evitar** — lo que probaron y no rindió. El fracaso ajeno sale gratis.
- **Qué hueco dejan** — el ángulo, formato o segmento que no están tocando. Aquí es donde el informe deja de describir y empieza a servir.

Y una sección de **hipótesis** aparte: lo que crees pero no puedes probar. Separarlo es lo que hace creíble el resto.

---

## 10. Errores que arruinan el informe

- **Ordenar por views absolutas.** Ya está explicado, y se sigue haciendo.
- **Promediar dos avatares** en uno que no existe.
- **Confundir "lo último" con "lo que funciona".** Lo reciente es lo que están probando, no lo que les funciona.
- **Fiarse del contador de urgencia** sin recargar en incógnito.
- **Leer los ads por fecha en vez de por longevidad.**
- **Resumir las transcripciones sin leerlas.** El patrón está en la repetición literal, y un resumen la borra: si dieciocho de veinte abren con la misma construcción, eso solo se ve leyendo las veinte.
- **Dar por hecho que el embudo empieza en el link de la bio.** En IG, muchas veces empieza en un DM que no deja rastro.
