# Rastrear el embudo

La parte que casi nadie hace y donde está la mitad del valor. Todo el mundo mira los creativos; casi nadie mira a dónde llevan.

---

## Semillas

Tres orígenes, todos ya cosechados:

1. **El link de la bio de IG** — `perfiles[].link_bio`
2. **Los `destino` de cada anuncio** — deduplicados por dominio+ruta, conservando las UTM
3. **Los links de las descripciones de YouTube** — regex sobre `description`

Y una cuarta que no es un link y se olvida siempre:

4. **Las palabras de DM en los captions** — "comenta LIBRO", "escríbeme GUÍA". Ese embudo empieza en el DM y no deja rastro en el navegador. Va al dossier como nodo `dm` con `sin_rastrear`, porque interactuar con la cuenta del competidor no es observar.

---

## El protocolo, nodo a nodo

En cada URL:

1. **Cadena de redirects completa.** Sigue los 30x y guarda cada salto. Los acortadores y los `l.instagram.com` esconden UTM que te dicen cómo nombran sus campañas.
2. **Captura a página completa.** JPEG, ancho 1280. Es la evidencia del informe.
3. **Identidad**: `title`, `h1`, meta description, `og:*`.
4. **El CTA principal.** El botón más grande, más arriba, más repetido. Guarda su texto **y su destino**: ese destino es el siguiente nodo.
5. **Todos los formularios**: campos, tipos, obligatoriedad, número de pasos. Cada campo es fricción puesta a propósito.
6. **Todo lo que parezca precio.** Regex de moneda sobre el texto visible, más lo tachado (`<s>`, `<del>`, clases con `strike`/`old`/`was`) para el ancla.
7. **Píxeles y herramientas.** De las peticiones de red, no del HTML: muchos se cargan por JS.
8. **Señales de urgencia**: contadores, "quedan N plazas", fechas límite.
9. **Todos los enlaces salientes** clasificados: mismo dominio / subdominio / herramienta conocida / externo.

Luego **sigue el CTA** y repite. Hasta el checkout, hasta un login, o hasta profundidad 6.

---

## Huellas: qué herramienta es cada cosa

Se detectan por dominio en las peticiones de red o por marcas en el HTML. El stack cuenta el modelo de negocio casi tan bien como la landing.

| Huella | Herramienta | Qué implica |
|---|---|---|
| `connect.facebook.net`, `/tr?id=` | Meta Pixel | Están comprando tráfico |
| `googletagmanager.com/gtag/js` | GA4 / GTM | |
| `analytics.tiktok.com` | TikTok Pixel | Compran también en TikTok |
| `static.hotjar.com`, `clarity.ms` | Hotjar / Clarity | Optimizan la página: hay volumen |
| `mccdn.me`, `manychat` | ManyChat | **Embudo por DM confirmado** |
| `embed.typeform.com` | Typeform | Aplicación con filtro |
| `assets.calendly.com`, `cal.com` | Calendly / Cal | Venta por llamada |
| `js.stripe.com`, `checkout.stripe.com` | Stripe | Cobro directo |
| `hotmart.com`, `pay.hotmart` | Hotmart | Infoproducto, mercado hispano |
| `kajabi`, `kartra`, `clickfunnels`, `systeme.io` | Constructores de embudo | |
| `msgsndr.com`, `gohighlevel` | GoHighLevel | Agencia o white-label |
| `shopify`, `cdn.shopify.com` | Shopify | E-commerce |
| `skool.com`, `circle.so`, `discord` | Comunidad | Retención dentro de comunidad |
| `player.vimeo.com`, `wistia`, `vturb`, `converteai` | Vídeo alojado | VSL. `vturb`/`converteai` son players de VSL puros |
| `klaviyo`, `activecampaign`, `mailerlite`, `brevo` | Email | Hay secuencia detrás |

---

## El script propone, tú decides

`funnel_crawl.mjs` clasifica cada nodo con reglas, y las reglas son **deliberadamente conservadoras**: ante la duda pone `landing`. Es una decisión, no una carencia. Una etiqueta equivocada engaña activamente —clasificar toda una tienda como `checkout` porque carga Stripe arruina el diagnóstico entero— mientras que `landing` solo significa "no encontré señal suficiente".

Tú tienes algo que el script no: **puedes mirar las capturas**. Ábrelas. Si un nodo etiquetado `landing` es evidentemente un VSL de venta o una página de aplicación, corrígelo en `dossier.embudo.nodos[].tipo` antes de generar el informe. Ese repaso de dos minutos sobre siete capturas es lo que convierte una lista de URLs en un embudo entendido.

Lo mismo con `embudo.arquetipo`: el script no lo rellena. Lo pones tú después de ver el conjunto.

## Tipos de nodo

`perfil` · `dm` · `bio-link` · `hub` (Linktree, Beacons) · `lead-magnet` · `vsl` · `landing` · `producto` · `formulario` · `calendario` · `checkout` · `upsell` · `comunidad` · `email` · `app`

Un nodo es `vsl` si hay un reproductor grande sin controles arriba del todo y el CTA está oculto hasta el minuto N. Ese patrón —botón que aparece pasados unos minutos— es diagnóstico: significa VSL largo y ticket alto.

---

## Reglas de conducta

**Se observa, no se participa.** Concretamente:

- **No envíes formularios.** Ni con datos falsos. Un lead falso le cuesta dinero real a alguien y ensucia sus datos.
- **No reserves llamadas ni compres nada.**
- **No sortees logins ni muros de pago.** Si algo pide credenciales, ahí termina la rama y se anota por qué.
- **No interactúes con las cuentas del competidor**: nada de comentar, ni de mandar DM, ni de suscribirse.
- **Respeta lo que no está abierto.** Solo páginas públicas.

Si el usuario quiere ver la secuencia de emails detrás de un lead magnet, eso es una decisión suya con su correo. Explícale qué implica y deja que lo haga él; no lo hagas por tu cuenta.

---

## Detalles técnicos que ahorran tiempo

- **Espera a `networkidle`** y luego 1,5 s más. Muchas landings montan el contenido tarde y capturas una página en blanco.
- **Viewport 1280×900, `deviceScaleFactor: 2`** para capturas nítidas, y `fullPage: true`.
- **Prueba también en móvil.** Muchos embudos de IG solo funcionan bien en móvil, y a veces la página es *distinta*. Si difieren, captura las dos: es un hallazgo.
- **Cierra cookies y popups** antes de capturar, o la evidencia sale tapada. Si hay banner de consentimiento, **rechaza lo no esencial**.
- **Guarda el HAR** por nodo: si luego falta un píxel, está ahí.
- **`localStorage.clear()` + recarga** en páginas con contador. Si el contador vuelve a empezar, la urgencia es falsa y va en el informe.
- **Timeout de 25 s por nodo** y sigue. Una landing lenta no puede tumbar el rastreo entero.
- **Deduplica por URL normalizada** (sin UTM, sin fragmento) o entrarás en bucle con los hubs.
