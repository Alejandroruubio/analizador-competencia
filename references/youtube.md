# Cosechar YouTube

La fuente fácil. `yt-dlp` da todo sin cuenta, sin token y sin coste. Lo único que hay que entender es cuándo usar el modo plano y cuándo el completo.

---

## Los dos modos, y por qué importa

**Plano** — instantáneo, lista el catálogo entero. **No trae `view_count` ni `timestamp`** (comprobado, no es un error de uso). Sirve para saber cuántos vídeos hay y decidir el alcance:

```bash
yt-dlp --flat-playlist --dump-json "https://www.youtube.com/@HANDLE/videos"
```

**Completo** — ~2,5 s por vídeo, trae todo lo que necesitas:

```bash
yt-dlp --dump-json --no-download --playlist-items 1-60 \
       "https://www.youtube.com/@HANDLE/videos" > raw/youtube_videos.jsonl
```

Campos útiles: `id`, `title`, `description`, `view_count`, `like_count`, `comment_count`, `upload_date` (AAAAMMDD), `duration`, `channel_follower_count`, `tags`, `thumbnail`, `chapters`.

El flujo correcto es: plano primero para dimensionar, luego completo sobre la porción elegida. Un canal de 900 vídeos en modo completo son casi 40 minutos — dilo antes de lanzarlo.

---

## Vídeos y shorts son dos catálogos

```
https://www.youtube.com/@HANDLE/videos    ← largo
https://www.youtube.com/@HANDLE/shorts    ← vertical
https://www.youtube.com/@HANDLE/streams   ← directos, normalmente ruido
```

Cosecha por separado y **rankea por separado**. Un short y un vídeo de 20 minutos no compiten por la misma métrica; mezclarlos hace que los shorts se coman el top y no aprendas nada.

El ordenar por populares desde la URL (`?view=0&sort=p`) **no funciona**: `yt-dlp` normaliza a la pestaña por defecto. Cosecha por fecha y ordena tú con el índice normalizado (`analisis.md` §1).

---

## Subtítulos gratis

Antes de transcribir con Whisper, comprueba si YouTube ya lo hizo:

```bash
yt-dlp --write-auto-subs --sub-langs "es,en" --skip-download \
       --sub-format vtt -o 'media/yt_%(id)s' "https://www.youtube.com/watch?v=ID"
```

Los automáticos vienen sin puntuación y con errores en nombres propios, pero traen marcas de tiempo y son instantáneos. Regla práctica: **subtítulos automáticos para leer y clasificar, Whisper para los vídeos del top** donde vas a citar literal.

---

## Descargar

Para analizar no hace falta 4K. 720p sobra y baja diez veces más rápido:

```bash
yt-dlp -f "bv*[height<=720]+ba/b[height<=720]" \
       -o 'media/yt_%(id)s.%(ext)s' "https://www.youtube.com/watch?v=ID"
```

Si solo vas a transcribir, ni descargues vídeo:

```bash
yt-dlp -f bestaudio -x --audio-format wav --postprocessor-args "-ar 16000 -ac 1" \
       -o 'media/yt_%(id)s.%(ext)s' "https://www.youtube.com/watch?v=ID"
```

16 kHz mono es exactamente lo que quiere `whisper-cli`, así te ahorras la conversión.

---

## Qué mirar que en IG no puedes

YouTube regala contexto que IG esconde:

- **`description`** — casi siempre lleva el link del embudo, a veces varios. Semillas gratis para el rastreo.
- **`chapters`** — la estructura del vídeo ya troceada por ellos.
- **`tags`** — cómo se posicionan y con qué compiten.
- **La miniatura** — en YouTube el hook es la miniatura y el título, no los primeros 3 s. Analiza el par miniatura+título como una unidad.
- **Los directos** — si hacen webinars, quedan grabados. Un webinar de venta entero, gratis, con la oferta completa dentro. Si existen, son la fuente más rica del informe.

---

## Trampas

- `upload_date` es AAAAMMDD, no ISO. Conviértelo.
- `view_count` puede venir `null` en directos programados o estrenos.
- Un canal con Shorts y vídeos largos tiene dos audiencias distintas. Si los shorts rinden 10× y los largos no, están captando por Shorts y no convirtiendo — eso es un diagnóstico, dilo.
- `channel_follower_count` viene repetido en cada vídeo: es el **actual**, no el que había al publicar. No lo uses para calcular tasas históricas.
