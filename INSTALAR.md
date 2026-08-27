# Instalar /competidor

Skill para **Claude Code**. Analiza a un competidor de arriba abajo: su contenido orgánico de
Instagram y YouTube, sus anuncios de la Meta Ads Library, y su embudo entero rastreado hasta el
checkout. Devuelve un informe HTML de un solo archivo.

**Funciona gratis de principio a fin.** No hace falta ninguna API de pago.

---

## 1. Copia la carpeta

Descomprime y mueve la carpeta `competidor` a tus skills de Claude Code:

```bash
mv competidor ~/.claude/skills/
```

Si la carpeta `~/.claude/skills/` no existe, créala antes:

```bash
mkdir -p ~/.claude/skills
```

## 2. Deja el entorno listo

```bash
bash ~/.claude/skills/competidor/scripts/doctor.sh
```

Te dice qué tienes y qué falta. Para que lo instale solo:

```bash
bash ~/.claude/skills/competidor/scripts/doctor.sh --instalar
```

Instala `yt-dlp`, `ffmpeg` y `whisper-cpp` por Homebrew, mete Playwright y Chromium dentro de la
propia skill, y baja el modelo de Whisper (**~1,6 GB, una sola vez**). Tarda unos minutos.

Vuelve a lanzar el doctor sin flags para confirmar que todo está en verde.

> **¿No tienes Homebrew?** Instálalo primero:
> `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`

## 3. Úsala

Abre Claude Code en cualquier carpeta y escribe:

```
analiza a fondo a @elhandledelcompetidor
```

Ya está. La skill se encarga del resto y te deja un `informe.html` en
`competidores/<nombre>-<fecha>/`.

---

## Qué necesitas y para qué

| | Para qué | Si no lo tienes |
|---|---|---|
| macOS + Homebrew | Instalar el resto | Nada funciona automáticamente |
| `yt-dlp` | YouTube y descargas | Sin orgánico de YouTube |
| `ffmpeg` | Fotogramas y audio | Sin fotogramas ni transcripción |
| `whisper-cpp` + modelo | Transcribir en local, gratis | Se usan los subtítulos automáticos de YouTube |
| Playwright + Chromium | Ads Library, embudo, Instagram | Sin anuncios y sin embudo |

Nada de esto sube a la nube: la transcripción corre en tu máquina.

## El grid de Instagram

Es lo único con truco, porque Instagram lo esconde tras el muro de login.

- **Sin sesión** sacas el perfil: seguidores, bio y el **link de la bio** — que ya es la primera
  semilla del embudo. El grid no.
- **Con tu propia sesión de Chrome** sacas todo, gratis. Cierra Chrome antes (Playwright no puede
  abrir un perfil que está en uso) y pásale la ruta del perfil.
- **Con Apify** sacas todo sin tocar tu sesión, por unos 0,16 $ cada 60 piezas. Es opcional.

Todo lo demás —anuncios, embudo, YouTube, transcripciones, fotogramas— va gratis siempre.

## Límites

Solo fuentes públicas: perfiles abiertos, la Meta Ads Library y páginas accesibles sin
credenciales. No envía formularios, no compra nada, no interactúa con las cuentas analizadas y no
entra en perfiles privados.

La Ads Library no publica rendimiento —no hay CTR ni CPA—, así que la longevidad de cada anuncio
es la mejor señal disponible. El informe lo dice donde toca.

## Si algo falla

Casi todo se arregla volviendo a lanzar el doctor:

```bash
bash ~/.claude/skills/competidor/scripts/doctor.sh
```

Te dice exactamente qué comando arregla cada cosa que falte.
