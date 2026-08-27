# /competidor

**Radiografía completa de un competidor, desde Claude Code.**

Le pasas un `@handle`. Te devuelve qué publican, qué anuncian, a quién le hablan, qué venden y
por dónde te llevan hasta el cobro — en un informe HTML de un solo archivo.

Funciona **gratis de principio a fin**. Ninguna API de pago es obligatoria.

![Longevidad de los anuncios de un competidor: 130 creativos, ninguno supera el umbral de 45 días](docs/longevidad.png)

---

## Qué hace

| | |
|---|---|
| **Orgánico** | Instagram y YouTube. Rankea por **índice normalizado**, no por views absolutas |
| **Publicidad** | Meta Ads Library entera, ordenada por **días activo** — la única señal de rendimiento que la biblioteca regala |
| **Medios** | Descarga los vídeos, los transcribe en local con Whisper y saca los fotogramas del hook |
| **Embudo** | Sigue cada enlace salto a salto con navegador real: redirects, capturas, CTAs, formularios, precios y píxeles |
| **Síntesis** | Avatar, oferta, ángulos, hooks, periodicidad y veredicto — con la evidencia enlazada a piezas concretas |

## Instalar

```bash
git clone https://github.com/Alejandroruubio/analizador-competencia.git ~/.claude/skills/competidor
bash ~/.claude/skills/competidor/scripts/doctor.sh --instalar
```

El doctor instala lo que falte (`yt-dlp`, `ffmpeg`, `whisper-cpp`, Playwright + Chromium) y baja el
modelo de Whisper — **~1,6 GB, una sola vez**. Vuelve a lanzarlo sin flags para confirmar.

Detalle completo en [INSTALAR.md](INSTALAR.md).

> **Requiere macOS con Homebrew.** En Linux hay que cambiar los comandos de instalación del doctor;
> en Windows no funciona tal cual.

## Usar

Abre Claude Code en cualquier carpeta y escribe:

```
analiza a fondo a @elhandledelcompetidor
```

Te deja el informe en `competidores/<nombre>-<fecha>/informe.html`. Un solo archivo, sin red, sin
dependencias: se abre con doble clic dentro de tres meses y sigue funcionando.

## Las tres ideas que lo hacen distinto

**Interceptar el XHR, no leer el DOM.** Instagram y la Ads Library repintan su maquetado cada pocas
semanas. Debajo hay un cable: el JSON que consume la propia app. Ese no cambia de idioma ni de
clases CSS.

**Las views absolutas mienten.** Premian a lo antiguo y a lo publicado cuando la cuenta ya era
grande. El índice divide cada pieza por la mediana de sus vecinas en el tiempo y del mismo formato:
un reel de 40k en una cuenta que promedia 8k dice más que uno de 300k de hace dos años.

**La longevidad es la métrica publicitaria.** Nadie deja corriendo un anuncio que pierde dinero. Un
creativo con 60+ días activo es un ganador confirmado; uno de 4 días es un test. Ordenar por fecha
te enseña lo que están probando; ordenar por longevidad te enseña lo que les da dinero.

## Cómo está montado

```
SKILL.md              el contrato: cinco fases, de encuadrar a informe
scripts/
  doctor.sh           comprueba e instala el entorno
  yt_harvest.py       YouTube vía yt-dlp                      · gratis
  ig_playwright.mjs   Instagram vía XHR interceptado          · gratis
  ads_playwright.mjs  Meta Ads Library vía XHR interceptado   · gratis
  media_pipeline.py   descarga + whisper.cpp + ffmpeg         · gratis
  funnel_crawl.mjs    rastreo del embudo con Playwright       · gratis
  build_report.py     dossier.json → informe.html
references/           el marco de análisis y las trampas de cada plataforma
assets/               la plantilla del informe, editable sin tocar Python
```

Todo aterriza en un único `dossier.json`. Cada script lee y escribe ahí, así que puedes repetir
cualquier paso sin rehacer los anteriores, y regenerar el informe sin volver a raspar nada.

## Límites

Solo fuentes públicas: perfiles abiertos, la Meta Ads Library y páginas accesibles sin credenciales.
**No envía formularios, no compra nada, no interactúa con las cuentas analizadas y no entra en
perfiles privados.**

La Ads Library no publica rendimiento —no hay CTR ni CPA—, así que cualquier estimación de eso sería
inventada. El informe marca como hipótesis lo que no puede probar, y dice de dónde sale cada número
con su fiabilidad.

El grid de Instagram es lo único con truco: Instagram lo esconde tras el muro de login. Sin sesión
sacas el perfil y el link de la bio; para las piezas hace falta tu propia sesión de Chrome (gratis)
o Apify (~0,16 $ cada 60 piezas, opcional).

## Se actualiza

Esto cambia cuando Meta o Instagram cambian. Dale a **Watch → Releases** arriba para que te llegue
aviso cuando saque versión nueva.

## Licencia

MIT. Haz lo que quieras con ello.
