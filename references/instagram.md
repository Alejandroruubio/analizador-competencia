# Cosechar Instagram

IG es la fuente difícil: no hay API pública para perfiles ajenos y el HTML cambia cada pocas semanas. Tres rutas. **Empieza por la gratis y sube solo si hace falta.**

---

## Ruta 1 — Playwright (gratis)

```bash
node scripts/ig_playwright.mjs --handle marca --max 60 --out raw/instagram.json
node scripts/ig_playwright.mjs --handle marca --perfil-chrome "$HOME/Library/Application Support/Google/Chrome/Default"
```

**No se parsea el HTML, se intercepta el XHR.** IG pinta el feed desde su GraphQL interno (`/graphql/query`, `/api/v1/feed/…`); escuchar la respuesta da el mismo JSON que consume la app. El script busca recursivamente cualquier objeto con `code`+`taken_at` o `shortcode`+`taken_at_timestamp` en vez de fiarse del nombre de la conexión, que IG renombra cada dos por tres.

**Qué sale sin sesión, comprobado:**

| | Anónimo | Con `--perfil-chrome` |
|---|---|---|
| Perfil (seguidores, bio, verificado) | ✅ | ✅ |
| **Link de la bio** | ✅ — ya es la primera semilla del embudo | ✅ |
| Grid de publicaciones | ❌ muro de login | ✅ |
| Métricas por pieza | ❌ | ✅ |

O sea: **el modo anónimo no es inútil aunque saque cero piezas.** Devuelve el perfil y el `externalUrl`, y con eso el rastreo del embudo arranca igual. Dilo así al usuario en vez de presentarlo como un fallo.

Para el grid hace falta la sesión del propio usuario. Eso no es sortear un login: no se introducen credenciales, no se crea ninguna cuenta y el script **para solo** si el perfil es privado. Hay que **cerrar Chrome antes**, porque Playwright no puede abrir un perfil en uso — avísalo antes, no después del error.

La salida imita los nombres de campo de Apify, así que `ig_harvest.py` la consume sin cambiar nada. Márcala con `--fiabilidad media`: son números de pantalla.

---

## Ruta 2 — Apify (de pago)

La que siempre funciona. **Cotiza y espera un OK antes de lanzarla.**

| Actor | Para qué | Precio |
|---|---|---|
| `apify/instagram-scraper` | Piezas: posts, reels, carruseles | 0,0027 $/resultado |
| `apify/instagram-profile-scraper` | Perfil suelto | 0,0026 $/perfil |

Con 60 piezas son ~0,16 $. Existe también `apify/instagram-reel-scraper`, que transcribe y descarga por su cuenta: **no lo uses para eso.** Cobra 0,048 $/minuto de transcripción y 0,02 $/MB, cuando aquí transcribimos gratis con `whisper-cli` y descargamos con `curl`. Sale entre veinte y cien veces más caro por el mismo resultado.

**Vía MCP** (`call-actor`, sin token):

```json
{
  "directUrls": ["https://www.instagram.com/HANDLE/"],
  "resultsType": "posts",
  "resultsLimit": 60,
  "onlyPostsNewerThan": "2026-02-01",
  "addParentData": true
}
```

`addParentData: true` mete los datos del perfil en cada item y te ahorra la segunda llamada.

**Vía HTTP** con `APIFY_TOKEN`:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/apify~instagram-scraper/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"directUrls":["https://www.instagram.com/HANDLE/"],"resultsType":"posts","resultsLimit":60,"addParentData":true}' \
  > raw/instagram.json
```

`run-sync-get-dataset-items` bloquea hasta terminar y devuelve el dataset. Tope de 5 minutos: por encima de ~200 resultados usa el arranque asíncrono (`POST /runs`), sondea `GET /actor-runs/{id}` hasta `SUCCEEDED` y lee `GET /datasets/{defaultDatasetId}/items`.

### Campos que devuelve de verdad

| Campo | Notas |
|---|---|
| `shortCode`, `url`, `type` (`Video`/`Image`/`Sidecar`) | `Sidecar` = carrusel |
| `caption`, `hashtags[]`, `mentions[]` | Literal, con saltos de línea |
| `timestamp` | ISO 8601 UTC |
| `likesCount`, `commentsCount` | **`-1` significa oculto, no cero** |
| `videoViewCount`, `videoPlayCount` | Solo vídeos. `playCount` es lo que IG enseña como "reproducciones" |
| `videoUrl` | URL del CDN, **caduca en horas** |
| `displayUrl` | Miniatura |
| `videoDuration` | Segundos, decimal |
| `isSponsored` | Si es `true`, no es orgánico: fuera del ranking |
| `latestComments[]` | Oro para el avatar: quién pregunta y qué |

**Trampas conocidas:**

- `videoUrl` caduca. **Descarga en la misma sesión**, con `--descargar`.
- Los posts fijados salen primero y desordenan el eje temporal. Ordena por `timestamp` antes de calcular índices (los scripts ya lo hacen).
- Las historias destacadas no vienen con `resultsType: "posts"`; van con `"stories"` y solo si son públicas.
- Los carruseles traen `childPosts[]` con cada slide. En un carrusel el "hook" es la primera slide.

---

## Ruta 3 — `yt-dlp` para descargar

`yt-dlp` no lista perfiles, pero descarga una URL pública de reel que ya tengas:

```bash
yt-dlp -o 'media/ig_%(id)s.%(ext)s' "https://www.instagram.com/reel/CODE/"
```

Es el respaldo cuando `videoUrl` de Apify ya caducó. Falla a menudo en IG; si falla, sigue con el resto y anota la pieza como `media: null`.

---

## Después de cosechar

1. **Descarga los vídeos ya**, antes de que caduquen las URL del CDN:
   `curl -sL "$videoUrl" -o media/ig_<shortcode>.mp4`
2. Normaliza a `piezas[]` del dossier (`references/dossier.md`).
3. `isSponsored: true` fuera del ranking orgánico — pero guárdalos: un post promocionado es un anuncio que te están enseñando gratis.
4. Calcula índices **por formato**: reels contra reels, carruseles contra carruseles.
5. Busca palabras de DM en los captions — `comenta`, `escribe`, `manda`, `DM`, `envíame` seguidos de una palabra en mayúsculas. Eso es la puerta del embudo y va a `dm_keyword`.
