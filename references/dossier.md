# `dossier.json` — el contrato

Todo lo que se cosecha se normaliza aquí. `build_report.py` **solo** lee de este archivo: si un dato no está en el dossier, no sale en el informe.

Campos desconocidos van `null`, nunca inventados ni a cero. `0` significa "cero medido"; `null` significa "no lo sé", y el informe los pinta distinto.

## Raíz

```json
{
  "meta":        { "generado": "2026-08-25T14:02:00Z", "version": "1.0",
                   "profundidad": "estandar", "pais_ads": "ES", "idioma": "es" },
  "competidor":  { "nombre": "...", "web": "...", "resumen": "...",
                   "handles": { "instagram": "...", "youtube": "...", "tiktok": null } },
  "perfiles":    [ Perfil ],
  "piezas":      [ Pieza ],
  "anuncios":    [ Anuncio ],
  "embudo":      Embudo,
  "sintesis":    Sintesis,
  "fuentes":     [ Fuente ]
}
```

## Perfil

```json
{ "plataforma": "instagram|youtube", "handle": "@x", "url": "...",
  "nombre": "...", "bio": "...", "link_bio": "...", "verificado": true,
  "seguidores": 48200, "siguiendo": 312, "n_piezas_totales": 941,
  "n_piezas_cosechadas": 60, "avatar_img": "media/perfil_ig.jpg" }
```

## Pieza — una publicación orgánica

```json
{
  "id": "ig_C8xY2",
  "plataforma": "instagram|youtube",
  "tipo": "reel|carrusel|imagen|short|video",
  "url": "...",
  "fecha": "2026-07-14T18:30:00Z",
  "titulo": null,
  "caption": "texto completo, literal",
  "hashtags": ["#x"],
  "duracion_s": 47.2,

  "metricas": { "views": 82100, "likes": 4210, "comments": 188,
                "shares": null, "saves": null },
  "er": 0.0534,
  "indice": 3.1,
  "outlier": true,
  "rango": 2,

  "media":  { "video": "media/ig_C8xY2.mp4", "thumb": "media/ig_C8xY2_thumb.jpg",
              "frames_hook": ["media/ig_C8xY2_h00.jpg", "..."],
              "frames_escena": ["..."] },
  "transcripcion": { "idioma": "es", "texto": "...",
                     "segmentos": [ { "t0": 0.0, "t1": 2.4, "txt": "..." } ] },

  "hook":       { "texto_3s": "...", "texto_pantalla": "...", "tipo": "callout-avatar" },
  "estructura": [ { "beat": "hook|problema|mecanismo|prueba|oferta|cta",
                    "t0": 0.0, "t1": 3.0 } ],
  "cta":        "link en bio",
  "dm_keyword": "LIBRO",
  "notas":      "..."
}
```

`indice` = `views` ÷ mediana de las 10 piezas vecinas en el tiempo **del mismo formato y plataforma**. Es el único ranking en el que se puede confiar (ver `analisis.md` §1). `rango` es la posición tras ordenar por `indice`. Si `views` es `null`, `indice` y `rango` son `null` y la pieza queda fuera del ranking.

## Anuncio — un creativo de la Ads Library

```json
{
  "id": "1234567890",
  "url": "https://www.facebook.com/ads/library/?id=1234567890",
  "estado": "activo|inactivo",
  "inicio": "2026-04-02", "fin": null, "dias_activo": 145,
  "plataformas": ["facebook", "instagram"],
  "paises": ["ES", "MX"], "idiomas": ["es"],

  "grupo": "g3",
  "n_variantes": 9,

  "copy_primario": "...", "titular": "...", "descripcion": "...",
  "cta": "Más información",
  "destino": "https://...",

  "tipo_media": "video|imagen|carrusel",
  "media": { "video": "media/ad_1234.mp4", "thumb": "...",
             "frames_hook": ["..."], "frames_escena": ["..."] },
  "transcripcion": { "idioma": "es", "texto": "...", "segmentos": [] },

  "gasto_ue":      { "min": 1500, "max": 2000, "moneda": "EUR" },
  "impresiones_ue":{ "min": 200000, "max": 250000 },

  "hook": { "texto_3s": "...", "tipo": "resultado-numero" },
  "angulo": "ahorro de tiempo",
  "ganador": true
}
```

`grupo` agrupa variantes del mismo ángulo (mismo copy o mismo destino). `ganador` = `dias_activo >= 45` **o** `n_variantes >= 5`. Los dos criterios dicen lo mismo por caminos distintos: alguien está pagando de su bolsillo para que eso siga vivo.

## Embudo

```json
{
  "arquetipo": "vsl-aplicacion-llamada",
  "nodos": [
    { "id": "n0", "tipo": "perfil|dm|bio-link|hub|lead-magnet|vsl|landing|
                            formulario|calendario|checkout|upsell|comunidad|email",
      "url": "...", "url_final": "...", "redirects": ["...", "..."],
      "titulo": "...", "h1": "...",
      "captura": "funnel/n1.jpg",
      "cta_principal": { "texto": "Reservar llamada", "destino": "..." },
      "formulario": { "campos": ["nombre", "email", "facturacion_mensual"], "pasos": 3 },
      "precio_visible": null, "precio_ancla": null,
      "pixeles": ["meta", "ga4", "hotjar"],
      "herramientas": ["Typeform", "Calendly"],
      "notas": "sin precio en toda la página" } ],
  "aristas": [ { "de": "n0", "a": "n1", "via": "link en bio" } ],
  "sin_rastrear": [ { "motivo": "empieza en DM", "detalle": "comenta LIBRO" } ]
}
```

## Sintesis

```json
{
  "veredicto": ["tres a cinco frases, lo que dirías en un ascensor"],
  "avatar": [ { "nombre": "Dueño de agencia estancado en 10k/mes",
                "descripcion": "...", "peso": 0.7,
                "senales": ["ig_C8xY2", "ad_1234"],
                "objeciones": ["ya lo he probado", "no tengo tiempo"] } ],
  "oferta": { "producto": "...", "promesa": "...", "mecanismo": "...",
              "formato": "...", "precio": null, "ancla": null,
              "garantia": "...", "urgencia": "...", "bonus": ["..."],
              "como_vende": "llamada de venta",
              "evidencia": ["n3", "n4"] },
  "angulos": [ { "angulo": "...", "indice_medio": 2.4, "n": 7,
                 "evidencia": ["ig_..."] } ],
  "hooks":   [ { "tipo": "callout-avatar", "n": 9, "indice_medio": 2.9,
                 "ejemplo": "Si eres X y te pasa Y..." } ],
  "periodicidad": { "por_semana": { "reel": 4.2, "carrusel": 1.1 },
                    "heatmap": [[0,0,1,...], ...],
                    "mejor_franja": "mar-jue 19-21h",
                    "huecos": ["3 semanas sin publicar en agosto"],
                    "ads": { "nuevos_por_semana": 3.5, "vida_mediana_dias": 22 },
                    "notas": "..." },
  "que_robar":  [ { "que": "...", "porque": "...", "evidencia": ["..."] } ],
  "que_evitar": [ { "que": "...", "porque": "..." } ],
  "hueco":      [ { "que": "...", "porque": "..." } ],
  "hipotesis":  [ "lo que no puedes probar, aquí y marcado como tal" ]
}
```

`heatmap` es una matriz 7×24 (lunes→domingo × hora local) con el conteo de publicaciones.

## Fuente

```json
{ "que": "instagram/piezas", "como": "apify/instagram-scraper via MCP",
  "cuando": "2026-08-25T13:40:00Z", "n": 60, "coste_usd": 0.16,
  "fiabilidad": "alta|media|baja", "notas": "views ausentes en 4 piezas" }
```

`fiabilidad` baja para cualquier cosa raspada con Playwright sin API: son números de pantalla, redondeados y a veces mentirosos. El informe lo advierte.
