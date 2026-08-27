---
name: competidor
description: Radiografía completa de un competidor. Extrae su contenido orgánico que mejor funciona en Instagram y YouTube, sus anuncios de la Meta Ads Library, descarga y transcribe los vídeos, saca los frames del hook, rastrea el embudo entero con Playwright hasta el checkout, y devuelve un informe HTML autocontenido en blanco y negro. Funciona gratis de principio a fin; Apify es opcional y solo para acelerar. Úsala siempre que aparezca un @handle, una URL de perfil o una marca y el usuario quiera saber qué están haciendo por dentro. Se dispara con /competidor, "analiza a este competidor", "radiografía de @x", "qué ads está corriendo", "desglósame su embudo", "cómo es su oferta", "a quién le hablan", "qué reels le funcionan", "cuánto publican", competitor analysis, ad spy, funnel teardown, swipe file.
---

# /competidor

Radiografía de un competidor: **qué publican, qué anuncian, a quién le hablan, qué venden y por dónde te llevan hasta el cobro.**

Cinco fases: **encuadrar → cosechar → procesar → rastrear el embudo → sintetizar.**
El entregable es un único `informe.html` autocontenido, blanco y negro. Todo lo demás existe para alimentarlo.

**Todo funciona gratis.** Ads Library, embudo, YouTube, transcripción y frames van con herramientas locales y Playwright, sin token y sin coste. Apify solo entra donde de verdad hace falta —el grid de Instagram— y siempre pidiendo permiso antes.

---

## 0. Puesta a punto

La primera vez, monta el entorno **con el usuario delante**. Es la única parte con fricción y merece dos minutos de acompañamiento en vez de un error críptico a mitad de cosecha.

```
bash ~/.claude/skills/competidor/scripts/doctor.sh
```

Imprime qué hay, qué falta y —lo importante— **qué rutas quedan disponibles con lo que hay**. Si falta algo:

```
bash ~/.claude/skills/competidor/scripts/doctor.sh --instalar
```

Instala `yt-dlp`, `ffmpeg` y `whisper-cpp` por Homebrew, mete Playwright y Chromium dentro de la propia skill, y baja el modelo de Whisper (~1,6 GB, una sola vez). Vuelve a lanzar el doctor sin flags para confirmar.

**Cómo acompañar al usuario aquí:**

- **Enséñale el diagnóstico antes de instalar nada.** Que vea qué le falta y qué va a bajar; 1,6 GB de modelo no se descargan a espaldas de nadie.
- **Nada de esto es imprescindible a la vez.** Con `yt-dlp` + `ffmpeg` ya hay informe de YouTube. Playwright abre la Ads Library y el embudo, que es donde está el grueso del valor. Whisper solo añade las transcripciones.
- **Si Homebrew no está**, dilo y para: instalarlo es decisión suya (`/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`).
- **Apify es opcional.** No lo pidas de entrada. Sácalo solo cuando toque el grid de Instagram, con el número delante: 60 piezas ≈ 0,16 $.
- **Para IG con sesión propia**, el usuario tiene que cerrar Chrome primero: Playwright no puede abrir un perfil en uso. Avísalo antes, no después.

---

## 1. Encuadrar

Dos minutos aquí ahorran una hora de cosecha inútil. **Pregunta solo lo que falte** — si ya dieron el handle y dijeron "todo", tira.

| Dato | Por defecto |
|---|---|
| Handles / URLs | Los que hayan dado. Si dan uno, **busca los demás** (bio de IG, web, footer) |
| Profundidad | `estandar` |
| País para la Ads Library | `ES` |
| Idioma del informe | El del usuario |

Elegir mal la profundidad es el error caro: `total` sobre un perfil de 900 reels son horas de transcripción.

| | `rapida` | `estandar` | `total` |
|---|---|---|---|
| Piezas orgánicas | 30 recientes | 60 recientes | Todo el perfil |
| Vídeos procesados | Top 8 | Top 20 | Top 60 |
| Anuncios | 30 | 100 | Todos los activos |
| Embudo | Bio-link + 1 salto | Cadena completa | Completa + destino por anuncio |
| Tiempo | ~10 min | ~35 min | 1–4 h |
| Coste | 0 $ (o 0,10 $ con IG por Apify) | 0 $ (o ~0,20 $) | 0 $ (o 1–4 $) |

**Monta la carpeta de trabajo** en la raíz del proyecto:

```
competidores/<slug>-<AAAAMMDD>/
├── dossier.json      ← la única fuente de verdad
├── informe.html      ← el entregable
├── raw/              ← json crudo tal cual sale de cada fuente
├── media/            ← vídeos, frames, transcripciones
└── funnel/           ← capturas y trazas del rastreo
```

Todo se normaliza a `dossier.json` y el informe se construye **solo** desde ahí. Esa disciplina es lo que te deja re-generar el HTML cincuenta veces sin volver a raspar nada.

---

## 2. Cosechar

Las tres fuentes son independientes: **lánzalas en paralelo**. Si una falla, las otras dos siguen valiendo — un informe sin ads sigue siendo útil, uno que se cae entero no.

### YouTube · gratis

```bash
python3 ~/.claude/skills/competidor/scripts/yt_harvest.py @handle --dossier dossier.json --limit 60
```

Cosecha `/videos` y `/shorts` por separado, porque son formatos distintos y mezclarlos falsea el ranking. Detalles en `references/youtube.md`.

### Meta Ads Library · gratis

```bash
# 1. encontrar el page_id de la marca
node ~/.claude/skills/competidor/scripts/ads_playwright.mjs --resolver "nombre de la marca" --pais ES

# 2. cosechar (o --buscar "termino" si no aparece la pagina)
node ~/.claude/skills/competidor/scripts/ads_playwright.mjs --pagina PAGE_ID --pais ES --max 100 --out raw/ads.json

# 3. normalizar y descargar los videos
python3 ~/.claude/skills/competidor/scripts/ads_harvest.py --entrada raw/ads.json --dossier dossier.json --descargar
```

La biblioteca es pública y no pide login. El script **intercepta el XHR en vez de parsear el DOM**: los resultados llegan por `/api/graphql/` y ese JSON es el mismo que consume la app, así que aguanta rediseños y no depende del idioma. Si el endpoint cambia, cae solo al DOM y lo dice.

Dos cosas que son la mitad del valor y casi todo el mundo pasa por alto:

- **La longevidad es la métrica.** Nadie deja corriendo un anuncio que pierde dinero. 60+ días activo es un ganador confirmado; 4 días es un test. Ordena por días, no por fecha.
- **Las variantes delatan el presupuesto.** El mismo copy con diez creativos = están escalando ese ángulo. *Excepción:* en catálogo dinámico (DPA) el número de variantes es el tamaño del feed de productos, no un test creativo — el script ya los marca `dinamico`.

Detalles y trampas en `references/meta-ads.md`. Apify (`apify/facebook-ads-scraper`, 0,0058 $/anuncio) sigue ahí si el usuario prefiere pagar por comodidad, pero **no es la ruta por defecto**.

### Instagram · gratis a medias

```bash
node ~/.claude/skills/competidor/scripts/ig_playwright.mjs --handle marca --max 60 --out raw/instagram.json
python3 ~/.claude/skills/competidor/scripts/ig_harvest.py --entrada raw/instagram.json --dossier dossier.json --descargar --fiabilidad media
```

Aquí hay que ser honesto con el usuario, porque el resultado depende de algo que él controla:

| Modo | Qué saca |
|---|---|
| **Anónimo** | El **perfil**: seguidores, bio y el **link de la bio** — que ya es la primera semilla del embudo. El grid, no: IG lo esconde tras el muro de login |
| **Con `--perfil-chrome`** | Todo, gratis. Es la sesión del propio usuario, no un login sorteado. Hay que cerrar Chrome antes |
| **Apify** | Todo, ~0,0027 $/pieza. 60 piezas ≈ 0,16 $. **Cotiza y espera un OK antes de lanzarlo** |

Nunca inventes métricas de IG: si una ruta no da `playCount`, la pieza va al dossier con `views: null` y queda fuera del ranking. Detalles en `references/instagram.md`.

---

## 3. Procesar los medios

```bash
python3 ~/.claude/skills/competidor/scripts/media_pipeline.py --dossier dossier.json --top 20 --ads 12
```

Por cada vídeo elegido: descarga → transcribe con `whisper-cli` (local, gratis, ilimitado) → extrae frames → escribe al dossier. De uno en uno a propósito: en paralelo te comes el rate limit.

Los frames no son decoración, son evidencia:

- **Hook** — `0,0s`, `0,8s`, `1,6s`, `3,0s`. Aquí se gana o se pierde. **Míralos de verdad**: el texto en pantalla de los primeros 3 s suele contradecir lo que dice la voz, y esa tensión *es* el hook.
- **Estructura** — cambios de escena, máximo 12. Dan el ritmo de montaje y dónde está el corte a la oferta.

**Lee las transcripciones enteras y mira los frames tú mismo.** Lo que separa un informe que vale de uno que no es haber leído los veinte guiones y haber notado que dieciocho abren igual. Un resumen borra exactamente eso.

---

## 4. Rastrear el embudo

La parte que nadie hace y donde está el dinero.

```bash
node ~/.claude/skills/competidor/scripts/funnel_crawl.mjs --dossier dossier.json --out funnel/ --depth 6
```

Las semillas las saca solo del dossier: link de la bio, `destino` de cada anuncio y enlaces de las descripciones de YouTube. En cada nodo guarda la cadena de redirects con sus UTM, captura a página completa, el CTA **y su destino**, los campos de cada formulario, el precio visible y el ancla, los píxeles y las herramientas. Luego sigue el CTA. Y otra vez.

Detalles que cambian el diagnóstico y se escapan si no los buscas a propósito:

- **Puerta de DM.** Si los captions dicen "comenta LIBRO", el embudo **empieza en el DM**, no en el link de la bio. El script lo detecta en los captions y lo anota como nodo sin rastrear. Es el patrón dominante en IG y no deja rastro en el navegador.
- **El precio escondido es una decisión.** Sin precio en ninguna página y con "reserva una llamada" = venta por teléfono y ticket alto. Dilo.
- **Los píxeles dicen el stack**, y el stack suele contar el modelo de negocio entero.
- **La fricción es el filtro.** Un formulario que pregunta facturación mensual antes del calendario está descartando gente a propósito. Eso te dice el precio aunque no lo veas.

**El script propone, tú decides.** Clasifica cada nodo con reglas conservadoras: ante la duda pone `landing`, porque una etiqueta equivocada engaña más que una vaga. Pero tú puedes hacer algo que él no: **mirar las capturas**. Ábrelas, y corrige `dossier.embudo.nodos[].tipo` donde sea evidente. El `arquetipo` del embudo lo pones tú, no el script.

**No rellenes formularios, no envíes nada, no compres nada.** Se observa y se captura. Si el usuario quiere ver la secuencia de emails, esa es su decisión y su correo: explícasela, no la ejecutes por tu cuenta. Protocolo completo en `references/funnel.md`.

---

## 5. Sintetizar

Aquí es donde esto deja de ser un scraper. El marco está en **`references/analisis.md`** — léelo antes de escribir una sola conclusión. Lo esencial:

**Normaliza el rendimiento o no estás midiendo nada.** Las views absolutas premian a lo viejo y a lo publicado cuando la cuenta ya era grande. Lo que buscas es el `índice`: views divididas por la mediana de las diez piezas vecinas en el tiempo **y del mismo formato**. Índice ≥ 2,5 = outlier. Un reel de 40k en una cuenta que promedia 8k dice mucho más que uno de 300k de hace dos años. Los scripts ya lo calculan; tu trabajo es leerlo bien.

**Los siete cortes.** Un informe completo responde a los siete, con evidencia enlazada a piezas concretas:

1. **Avatar** — a quién le hablan. Si hay dos, son dos: no los promedies en un avatar de mentira.
2. **Oferta** — producto, promesa, mecanismo, formato, precio, ancla, garantía, urgencia.
3. **Ángulos** — los ejes narrativos que repiten, ordenados por cuánto rinden.
4. **Hooks** — los primeros 3 s, clasificados, con el índice medio de cada tipo.
5. **Embudo** — el grafo completo y su arquetipo.
6. **Periodicidad** — cadencia por formato, horas, huecos y longevidad de los anuncios.
7. **Veredicto** — qué robar, qué evitar, qué hueco están dejando abierto.

Escribe todo eso en `dossier.sintesis` con el esquema de `references/dossier.md`, y **marca como hipótesis lo que no puedas probar**. Un informe que suena seguro de todo es un informe en el que no se puede confiar en nada.

---

## 6. El informe

```bash
python3 ~/.claude/skills/competidor/scripts/build_report.py dossier.json --out informe.html
```

Un solo archivo, sin red, sin dependencias: imágenes en base64, datos embebidos. Se abre con doble clic dentro de tres meses y sigue funcionando. Si pesa demasiado para enviarlo, `--ligero` enlaza en vez de incrustar.

Blanco y negro de verdad: `#fff`, `#0a0a0a`, filetes de 1px, mucho aire. Sin color de acento, sin sombras, sin gradientes. La jerarquía se hace con peso, escala y espacio. Si algo necesita un color para entenderse, está mal maquetado.

Para retocar el diseño edita `assets/report_template.html` y re-ejecuta el build: el HTML se dibuja en cliente desde el JSON embebido, así que iterar el look no cuesta ni una llamada de red.

Al terminar, **di la ruta absoluta y no lo abras**. El usuario lo abre cuando quiere.

---

## 7. Las reglas

- **Solo fuentes públicas.** Perfiles abiertos, la Ads Library, páginas accesibles. Nada de perfiles privados, nada de sortear logins, nada de comprar ni enviar formularios, nada de interactuar con las cuentas analizadas. Si algo pide credenciales, ahí se para y se anota.
- **Cotiza antes de gastar.** Antes de lanzar cualquier actor de Apify, di volumen y coste en dólares y **espera un OK**. Una aprobación = una cosecha. El entorno corre en `bypassPermissions`: esta regla es el único freno antes de una factura sorpresa.
- **Nunca inventes un número.** Un dato que no tienes va como `null` y sale como "sin dato". Un hueco honesto vale más que una métrica plausible: la mitad del valor de esto es poder fiarse de las cifras.
- **Paraleliza las fuentes, serializa los medios.**
- **Guarda el crudo siempre.** `raw/` intacto. Cuando dentro de dos semanas una cifra no cuadre, es lo único que te salva.
- **Si una ruta falla, cae a la siguiente y dilo.** Nunca escondas que el orgánico salió por Playwright en vez de Apify: cambia la fiabilidad de los números y el usuario tiene que saberlo. El informe imprime la procedencia de cada bloque.

---

## 8. Claves

Se leen de `~/.claude/skills/competidor/.env` (copia `.env.ejemplo`). Si el proyecto actual tiene su propio `.env` con estas variables, ese manda. **Las dos son opcionales**: sin ninguna, la skill funciona entera menos el grid de Instagram.

| Variable | Para qué |
|---|---|
| `APIFY_TOKEN` | Ruta HTTP a Apify. Sin ella se usa la herramienta MCP `call-actor` si está autorizada |
| `CHROME_PROFILE_DIR` | Perfil de Chrome con sesión de IG, para la ruta gratis del grid |

Si una clave falta, **dilo y usa la ruta alternativa**. No la pidas por chat ni la escribas en un log.

---

## Mapa de referencias

Léelas cuando toques esa parte, no antes.

| Archivo | Cuándo |
|---|---|
| `references/analisis.md` | **El marco.** Normalización, taxonomía de hooks, avatar, oferta, periodicidad, veredicto |
| `references/dossier.md` | Esquema exacto de `dossier.json` — el contrato entre los scripts y el informe |
| `references/instagram.md` | Cosechar IG: las tres rutas, campos reales, trampas |
| `references/youtube.md` | Cosechar YT: recetas de `yt-dlp`, shorts vs vídeos, subtítulos |
| `references/meta-ads.md` | Ads Library: el endpoint real, esquema, respaldos, campos UE |
| `references/funnel.md` | Protocolo de rastreo: qué capturar en cada nodo, arquetipos, huellas de herramientas |
