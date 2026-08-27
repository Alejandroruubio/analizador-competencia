# Cosechar la Meta Ads Library

Es pública y no necesita login: Meta la abrió por obligación regulatoria. Todo lo que ve la biblioteca lo puedes ver tú.

---

## Las URL

```
Por página anunciante:
https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ES&view_all_page_id=PAGE_ID

Por palabra clave:
https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ES&q=TERMINO&search_type=keyword_unordered

Un anuncio suelto:
https://www.facebook.com/ads/library/?id=AD_ID
```

Parámetros que importan: `country` (código ISO; `ALL` existe pero tarda mucho), `active_status` (`active` / `inactive` / `all`), `ad_type` (`all` o `political_and_issue_ads`), `media_type`.

**Encontrar el `page_id`** cuando solo tienes el handle de IG: abre la Ads Library, busca por nombre de marca y coge el id de la sugerencia. Casi siempre la página de FB y la cuenta de IG cuelgan del mismo Business Manager, así que un anuncio que corre en IG aparece bajo la página de FB. Si el buscador no lo encuentra, mira el pie de la web del competidor o su página de FB.

---

## Ruta 1 — Playwright (gratis, la de por defecto)

```bash
node scripts/ads_playwright.mjs --resolver "nombre de la marca" --pais ES
node scripts/ads_playwright.mjs --pagina PAGE_ID --pais ES --max 100 --out raw/ads.json
node scripts/ads_playwright.mjs --buscar "termino" --pais ES --max 100 --out raw/ads.json
node scripts/ads_playwright.mjs --url "https://www.facebook.com/ads/library/?..." --out raw/ads.json
```

**No se parsea el DOM, se intercepta el XHR.** La biblioteca es una SPA que pinta desde su propio backend, y esa respuesta es el mismo JSON que consume la app: independiente del idioma, del maquetado y del próximo rediseño.

**El endpoint cambió.** Ya no es `/ads/library/async/search_ads/` sino **`/api/graphql/`** (POST), con esta forma:

```
data.ad_library_main.search_results_connection.edges[].node.collated_results[]
```

El script acepta las dos rutas y además filtra por contenido (`ad_archive_id` en el cuerpo), que aguanta mejor el siguiente cambio de nombre. Si nada devuelve resultados, cae solo a extraer del DOM y lo marca con `fiabilidad: media`.

### El esquema real de un anuncio

Comprobado contra la respuesta viva, no supuesto:

| Campo | Notas |
|---|---|
| `ad_archive_id` | El id de la biblioteca |
| `is_active` | Booleano. **Ojo con el nombre**: es snake_case, no `isActive` |
| `start_date`, `end_date` | **Epoch en segundos**, no ISO |
| `collation_count` | Variantes con la misma creatividad y texto. A menudo `null` |
| `total_active_time` | Segundos, cuando existe |
| `publisher_platform[]` | `FACEBOOK`, `INSTAGRAM`, `AUDIENCE_NETWORK`, `MESSENGER`, `THREADS` |
| `page_name`, `page_id` | |
| `spend`, `impressions_with_index`, `reach_estimate` | Solo con datos UE; casi siempre `null` fuera |
| `targeted_or_reached_countries[]` | Suele venir vacío |
| `snapshot.body.text` | El copy principal |
| `snapshot.title`, `link_description` | Titular y descripción |
| `snapshot.cta_text`, `cta_type` | `Shop now` / `SHOP_NOW` |
| `snapshot.link_url` | **La semilla del rastreo** |
| `snapshot.videos[]` | `video_hd_url`, `video_sd_url`, `video_preview_image_url` |
| `snapshot.images[]` | `original_image_url`, `resized_image_url` |
| `snapshot.cards[]` | Carrusel y catálogo dinámico, un objeto por tarjeta |
| `snapshot.display_format` | `DPA` / `DCO` = catálogo dinámico |
| `snapshot.page_like_count` | Seguidores de la página, gratis |

**El titular con `{{product.current_price}}` no es un error**: son anuncios de catálogo dinámico, donde Meta rellena la plantilla desde el feed de productos. `ads_harvest.py` los marca `dinamico: true`, y con razón: en ellos el número de variantes es el tamaño del catálogo, no un test creativo. Contarlos como ganadores por variantes infla la lista con ruido.

### Encontrar el `page_id`

`--resolver "nombre"` escribe en el buscador de la biblioteca y lee las sugerencias. Si no sale, cógelo a mano: abre la Ads Library, busca la marca y copia el `view_all_page_id` de la URL. También vale el id de su página de Facebook — la página de FB y la cuenta de IG casi siempre cuelgan del mismo Business Manager, así que un anuncio que corre en IG aparece bajo la página de FB.

---

## Ruta 2 — Apify (de pago, por comodidad)

Solo si el usuario prefiere pagar por no depender del navegador. **Cotiza y espera un OK antes de lanzarlo.**

`apify/facebook-ads-scraper` — 0,0058 $/anuncio:

```json
{
  "startUrls": [{ "url": "https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ES&view_all_page_id=PAGE_ID" }],
  "resultsLimit": 100,
  "activeStatus": "all",
  "isDetailsPerAd": true
}
```

`isDetailsPerAd: true` es la clave: sin eso no vienen ni el destino ni las variantes, y sin destino no hay embudo que rastrear.

Más barato para volumen grande: `azzouzana/meta-facebook-instagram-ads-library` a 0,0005 $/resultado (diez veces menos), que acepta directamente una URL de la Ads Library.

Lánzalo con la herramienta MCP `call-actor`, o por HTTP con `APIFY_TOKEN`. `ads_harvest.py` normaliza las dos salidas sin cambios: busca cada campo por varias rutas a propósito.

---

## Qué extraer, y en qué orden de importancia

| Dato | Por qué |
|---|---|
| **`inicio` → `dias_activo`** | **La métrica.** Nadie deja vivo un anuncio que pierde dinero |
| **`n_variantes`** | Mismo copy con 8 creativos = están escalando ese ángulo |
| `copy_primario` | El texto de arriba. El cuerpo del ángulo |
| `titular` + `descripcion` | Lo de debajo del creativo |
| `cta` | "Más información" vs "Comprar" separa lead-gen de venta directa |
| `destino` | **Semilla del rastreo.** Con sus UTM, que revelan cómo nombran sus campañas |
| `plataformas` | Solo IG, solo FB, o todo |
| `paises` / `idiomas` | Confirmación del avatar |
| `gasto_ue`, `impresiones_ue` | Solo UE, y en rangos. Aun así ordena por magnitud |
| vídeo / imagen | A `media_pipeline.py` igual que el orgánico |

---

## Cómo se leen

**Ordena por `dias_activo` descendente. Siempre.** Ordenar por fecha te enseña lo que están probando esta semana; ordenar por longevidad te enseña lo que les da dinero. La segunda pregunta es la que el usuario está pagando por responder.

Umbrales prácticos:

| Días activo | Lectura |
|---|---|
| 1–7 | Test. No concluyas nada |
| 8–30 | Sobrevive. Prometedor |
| 31–90 | **Ganador.** Está pagando su coste |
| 90+ | Evergreen. El pilar del negocio |

**Agrupa en `grupo`** por copy casi idéntico o mismo destino. Diez anuncios de un grupo no son diez ideas, son una idea con presupuesto. Y si arrancaron todos el mismo día, es escalado; si fueron entrando de uno en uno, es iteración.

**Cruza con el orgánico.** Los ángulos que están en ads y no en orgánico son los que convierten y no quieren regalar. Los que están en orgánico y no en ads suelen ser los que probaron en pago y no aguantaron. Ambas direcciones son conclusiones.

---

## Trampas

- **Anuncios ≠ gasto.** Cien anuncios pueden ser un presupuesto ridículo repartido en tests. La longevidad discrimina, el conteo no.
- **`country` filtra por dónde se ve, no por dónde está la empresa.** Un competidor español que vende a LATAM no aparece bien filtrando `ES`. Si el volumen sale raro, prueba `MX`, `AR`, `CO`, `US`.
- **Los vídeos caducan.** Descarga en la misma sesión.
- **La biblioteca no da rendimiento.** No hay CTR, ni CPA, ni conversiones. Cualquiera que te diga lo contrario está estimando. Si en el informe aparece un rendimiento estimado, va marcado como hipótesis.
- **Un anuncio sin `destino`** suele ser lead-gen nativo (formulario dentro de Meta) o tráfico a DM. Eso es un nodo del embudo igual, solo que no rastreable.
