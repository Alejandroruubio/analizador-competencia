#!/usr/bin/env node
/**
 * Rastrea el embudo entero con Playwright, salto a salto.
 *
 *   node funnel_crawl.mjs --dossier dossier.json --out funnel/ --depth 6
 *
 * Las semillas salen del propio dossier: link de la bio, destinos de los anuncios
 * y enlaces de las descripciones de YouTube. En cada nodo se guarda la cadena de
 * redirects, la captura, el CTA con su destino, los formularios, el precio, los
 * pixeles y las herramientas. Luego se sigue el CTA y se repite.
 *
 * Se observa, no se participa: no se envia ningun formulario, no se compra nada y
 * no se sortea ningun login. Ver references/funnel.md.
 */
import fs from 'node:fs'
import path from 'node:path'
import { chromium } from 'playwright'

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > -1 ? process.argv[i + 1] : d }
const flag = n => process.argv.includes('--' + n)

const DOSSIER = arg('dossier', 'dossier.json')
const OUT     = arg('out', 'funnel')
const DEPTH   = +arg('depth', 6)
const MAXNODOS= +arg('max', 40)
const RAMAS   = +arg('ramas', 2)
const PORHOST = +arg('por-host', 4)
const TIMEOUT = 25000

// --------------------------------------------------------------- huellas
const HUELLAS = [
  [/connect\.facebook\.net|facebook\.com\/tr/,        'Meta Pixel',    'pixel'],
  [/googletagmanager\.com|google-analytics\.com/,     'GA4 / GTM',     'pixel'],
  [/analytics\.tiktok\.com/,                          'TikTok Pixel',  'pixel'],
  [/static\.hotjar\.com|clarity\.ms/,                 'Hotjar/Clarity','pixel'],
  [/mccdn\.me|manychat/,                              'ManyChat',      'herramienta'],
  [/embed\.typeform\.com|typeform\.com/,              'Typeform',      'herramienta'],
  [/calendly\.com|cal\.com|savvycal/,                 'Calendly/Cal',  'herramienta'],
  [/js\.stripe\.com|checkout\.stripe\.com/,           'Stripe',        'herramienta'],
  [/hotmart\.com/,                                    'Hotmart',       'herramienta'],
  [/kajabi|kartra|clickfunnels|systeme\.io|leadpages/,'Constructor de embudos','herramienta'],
  [/msgsndr\.com|gohighlevel/,                        'GoHighLevel',   'herramienta'],
  [/cdn\.shopify\.com|myshopify/,                     'Shopify',       'herramienta'],
  [/skool\.com|circle\.so|discord\.(gg|com)/,         'Comunidad',     'herramienta'],
  [/player\.vimeo|wistia|vturb|converteai|panda(video)?/, 'Reproductor VSL','herramienta'],
  [/klaviyo|activecampaign|mailerlite|brevo|convertkit|mailchimp/,'Email marketing','herramienta'],
  [/paypal\.com|redsys|mercadopago/,                  'Pasarela de pago','herramienta'],
]

const ACCION = /(comprar|compra|apunt|reserv|agenda|agendar|book|solicita|aplica|apply|empieza|empezar|start|unirme|unete|únete|quiero|acceder|acceso|descargar|download|inscrib|registr|sign ?up|get |ver ahora|siguiente|continuar)/i
const COOKIES = /(aceptar|acepto|accept|entendido|got it|de acuerdo|rechazar|reject|solo (las )?necesarias|essential only|continuar sin aceptar)/i
// Callejones sin salida. Se excluyen tanto al elegir el CTA como al seguir enlaces:
// una landing sin boton claro acaba eligiendo "Politica de privacidad" como CTA, y
// desde ahi el rastreo se va a la AEPD y no vuelve. Ocho nodos de basura por uno malo.
const RUIDO = /(privacidad|privacy|t[eé]rminos|terms|cookie|legal|aviso-legal|aepd\.es|agpd|rgpd|gdpr|sharer\.php|\/help\/|\/reg\/|facebook\.com\/(?!ads\/library)|messenger\.com|instagram\.com|linkedin|twitter|x\.com|tiktok|youtu\.?be|vimeo|pinterest|wa\.me|whatsapp|mailto:)/i
const RUIDO_TXT = /(pol[ií]tica|privacidad|privacy|cookies?|t[eé]rminos|terms|aviso legal|legal)/i

// ----------------------------------------------------------------- utilidades
const norm = u => { try { const x = new URL(u); [...x.searchParams.keys()].forEach(k => /^(utm_|fbclid|gclid|ttclid|msclkid|_ga|ref)/i.test(k) && x.searchParams.delete(k)); x.hash=''; return x.origin + x.pathname.replace(/\/$/,'') + (x.search||'') } catch { return u } }
const host = u => { try { return new URL(u).hostname.replace(/^www\./,'') } catch { return '' } }
const abs  = (h, base) => { try { return new URL(h, base).href } catch { return null } }

function tipoNodo (n) {
  const u = n.url_final || n.url || ''
  let ruta = '', dominio = ''
  try { const x = new URL(u); ruta = x.pathname.toLowerCase(); dominio = x.hostname.toLowerCase() } catch {}
  const t = ((n.titulo||'') + ' ' + (n.h1||'')).toLowerCase()
  const hs = n.herramientas || []
  const pago = hs.includes('Stripe') || hs.includes('Hotmart') || hs.includes('Pasarela de pago')

  // Un formulario de newsletter o un buscador no convierten la pagina en un
  // formulario: casi todas las tiendas llevan los dos en el pie. Solo cuentan los
  // campos que piden algo del visitante mas alla del correo
  const campos = (n.formulario?.campos || []).filter(c =>
    !/^(q|s|search|buscar|query|newsletter|email|correo|mail|_|utm|hidden|token|csrf)/i.test(c))
  const formularioReal = campos.length >= 2

  if (/m\.me\/|messenger\.com|messenger_doc|facebook\.com\/messages|ig\.me\//.test(u)) return 'dm'
  if (/linktr\.ee|beacons\.ai|bio\.link|linkin\.bio|milkshake|taplink|stan\.store/.test(u)) return 'hub'
  // en una tienda Shopify el JS de Stripe carga en TODAS las paginas: la huella de la
  // pasarela sola no hace checkout, hace falta que la URL o el titulo lo digan
  if (/\/(checkout|cart|carrito|pago|payment|pay|order|pedido)(\/|$)/.test(ruta)
      || /^(checkout|pay|buy|pago)\./.test(dominio) || /finalizar (compra|pedido)/.test(t)) return 'checkout'
  if (hs.includes('Calendly/Cal') || /calendly|cal\.com|savvycal/.test(dominio)
      || /agenda|reserva tu|book a|elige.*hora/.test(t)) return 'calendario'
  // las herramientas de formulario son inequivocas: si la pagina ES un typeform, lo es
  if (hs.includes('Typeform') || /typeform|tally\.so|jotform/.test(dominio)) return 'formulario'
  if (/gracias|thank ?you|confirmacion|confirmación/.test(t + ruta)) return 'upsell'
  if (hs.includes('Comunidad')) return 'comunidad'
  // el comercio manda sobre lo demas: un video grande en una ficha de producto no es
  // una VSL, y el formulario del pie no es una aplicacion
  const ctaTxt = (n.cta_principal?.texto || '').toLowerCase()
  const carrito = /(a[nñ]adir|agregar|add to (cart|bag)|comprar|buy now|al carrito|cesta)/.test(ctaTxt)
  if (n.precio_visible && (carrito || pago || hs.includes('Shopify'))) return 'producto'
  if (hs.includes('Reproductor VSL') || n.vsl) return 'vsl'
  if (/gratis|free|descarga|guia|guía|ebook|masterclass|webinar|checklist|plantilla|lead ?magnet/.test(t)) return 'lead-magnet'
  if (formularioReal) return 'formulario'
  return 'landing'
}

// -------------------------------------------------------------- extraccion
async function extraer (page) {
  return page.evaluate(({ ACCION_S }) => {
    const ACCION = new RegExp(ACCION_S, 'i')
    const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el)
      return r.width > 8 && r.height > 8 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.1 }
    const txt = el => (el.innerText || el.value || el.getAttribute?.('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 90)

    const clicables = [...document.querySelectorAll('a[href],button,[role="button"],input[type="submit"]')]
      .filter(vis).map(el => { const r = el.getBoundingClientRect()
        const t = txt(el); const href = el.tagName === 'A' ? el.href : null
        return { texto: t, href, area: Math.round(r.width * r.height),
                 top: Math.round(r.top + scrollY), puntua: Math.round(r.width*r.height) * (ACCION.test(t) ? 3 : 1) } })
      .filter(x => x.texto && x.texto.length > 1)
      .sort((a, b) => b.puntua - a.puntua)

    const formularios = [...document.querySelectorAll('form')].filter(vis).map(f => ({
      campos: [...f.querySelectorAll('input,select,textarea')]
        .filter(i => !['hidden','submit','button'].includes(i.type))
        .map(i => (i.name || i.id || i.placeholder || i.type || '').slice(0, 40)).filter(Boolean),
      accion: f.getAttribute('action') || null,
      boton: txt(f.querySelector('[type=submit],button') || {}) || null }))
      .filter(f => f.campos.length)

    const cuerpo = document.body.innerText || ''
    const precios = [...cuerpo.matchAll(/(?:€|\$|USD|EUR|MXN|£)\s?\d[\d.,]{0,9}|\d[\d.,]{0,9}\s?(?:€|EUR|USD|\$|£)/g)].map(m => m[0].trim())
    const tachados = [...document.querySelectorAll('s,del,strike,[class*="strike"],[class*="old-price"],[class*="was"],[class*="tachado"]')]
      .filter(vis).map(e => txt(e)).filter(t => /\d/.test(t))

    const urgencia = [...cuerpo.matchAll(/(quedan?\s+\d+\s+\w+|\d+\s+plazas?|solo\s+hoy|termina\s+en|last\s+chance|se\s+cierra|oferta\s+termina|\d{1,2}:\d{2}:\d{2})/gi)].map(m => m[0]).slice(0, 5)

    const video = [...document.querySelectorAll('video,iframe')].filter(vis)
      .some(el => { const r = el.getBoundingClientRect(); return r.width > 380 && r.top < 900 })

    return {
      titulo: document.title || null,
      h1: (document.querySelector('h1')?.innerText || '').trim().slice(0, 200) || null,
      meta: document.querySelector('meta[name="description"]')?.content?.slice(0, 300) || null,
      og: document.querySelector('meta[property="og:title"]')?.content || null,
      clicables: clicables.slice(0, 14),
      formulario: formularios.length ? { campos: [...new Set(formularios.flatMap(f => f.campos))].slice(0, 20),
                                         pasos: formularios.length, boton: formularios[0].boton } : null,
      precios: [...new Set(precios)].slice(0, 12),
      precio_ancla: tachados[0] || null,
      urgencia,
      vsl: video,
      salientes: [...new Set([...document.querySelectorAll('a[href^="http"]')].filter(vis).map(a => a.href))].slice(0, 60),
      texto: cuerpo.replace(/\s+/g, ' ').slice(0, 4000),
    }
  }, { ACCION_S: ACCION.source })
}

function valorNumerico (p) {
  let n = String(p).replace(/[^\d.,]/g, '')
  // "$100,000" son cien mil, no cien. Manda el ultimo separador, y solo es decimal si
  // le siguen una o dos cifras: 1.234,56 → 1234.56 · 100,000 → 100000 · 49 → 49
  const ult = Math.max(n.lastIndexOf('.'), n.lastIndexOf(','))
  if (ult > -1 && n.length - ult - 1 <= 2 && n.length - ult - 1 > 0)
    n = n.slice(0, ult).replace(/[.,]/g, '') + '.' + n.slice(ult + 1)
  else n = n.replace(/[.,]/g, '')
  return parseFloat(n) || 0
}

/** "$100.000" en una landing casi siempre es el resultado que prometen, no el precio.
 *  Se descartan los importes desmesurados; si no queda ninguno plausible, mejor null
 *  que una cifra inventada. Los demas siguen en precios_todos por si acaso. */
function precioProbable (precios) {
  if (!precios?.length) return null
  const plausibles = precios.filter(p => { const v = valorNumerico(p); return v > 0 && v <= 20000 })
  if (!plausibles.length) return null
  const cuenta = {}
  for (const p of plausibles) cuenta[p] = (cuenta[p] || 0) + 1
  return plausibles.slice().sort((a, b) =>
    (cuenta[b] - cuenta[a]) || (plausibles.indexOf(a) - plausibles.indexOf(b)))[0]
}

async function cerrarBanners (page) {
  for (const t of ['button', '[role="button"]', 'a']) {
    const els = await page.$$(t)
    for (const el of els.slice(0, 40)) {
      const s = ((await el.innerText().catch(() => '')) || '').trim()
      // se prefiere rechazar lo no esencial; solo se acepta si no hay alternativa
      if (s && s.length < 40 && COOKIES.test(s) && /rechaz|reject|necesarias|essential|sin aceptar/i.test(s)) {
        await el.click({ timeout: 1500 }).catch(() => {}); await page.waitForTimeout(400); return
      }
    }
  }
  for (const el of (await page.$$('button')).slice(0, 40)) {
    const s = ((await el.innerText().catch(() => '')) || '').trim()
    if (s && s.length < 40 && COOKIES.test(s)) { await el.click({ timeout: 1500 }).catch(() => {}); await page.waitForTimeout(400); return }
  }
}

// ---------------------------------------------------------------- semillas
function semillas (d) {
  const out = []
  const push = (url, via) => { if (url && /^https?:/.test(url)) out.push({ url, via }) }
  for (const p of d.perfiles || []) push(p.link_bio, `bio de ${p.plataforma}`)
  for (const a of d.anuncios || []) push(a.destino, `anuncio ${a.id}`)
  for (const p of d.piezas || []) for (const u of (p.enlaces || []).slice(0, 2)) push(u, `pieza ${p.id}`)
  const vistos = new Set(), unicas = []
  for (const s of out) { const k = norm(s.url); if (!vistos.has(k)) { vistos.add(k); unicas.push(s) } }
  // Tope por dominio: veinte anuncios que apuntan a la misma tienda no son veinte
  // embudos, son uno. Sin esto el rastreo se come el presupuesto en una sola marca
  // y nunca llega al typeform ni al calendario que cuelgan de otro dominio.
  const porHost = {}, repartidas = []
  for (const s of unicas) {
    const h = host(s.url)
    porHost[h] = (porHost[h] || 0) + 1
    if (porHost[h] <= PORHOST) repartidas.push(s)
  }
  repartidas.sort((a, b) => porHost[host(a.url)] - porHost[host(b.url)])
  return repartidas
}

// -------------------------------------------------------------------- main
const d = JSON.parse(fs.readFileSync(DOSSIER, 'utf8'))
fs.mkdirSync(OUT, { recursive: true })

const cola = semillas(d).map(s => ({ ...s, prof: 0, padre: null }))
if (!cola.length) { console.log('  ! sin semillas: cosecha IG/ads primero'); process.exit(1) }
console.log(`  · ${cola.length} semillas, profundidad ${DEPTH}, tope ${MAXNODOS} nodos`)

const navegador = await chromium.launch({ headless: true })
const ctx = await navegador.newContext({
  viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2,
  locale: 'es-ES', timezoneId: 'Europe/Madrid',
  userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
})

const nodos = [], aristas = [], vistos = new Set()
let i = 0

while (cola.length && nodos.length < MAXNODOS) {
  const job = cola.shift()
  const clave = norm(job.url)
  if (vistos.has(clave)) { if (job.padre) aristas.push({ de: job.padre, a: [...vistos].indexOf(clave) > -1 ? `n${[...vistos].indexOf(clave)}` : null, via: job.via }); continue }
  vistos.add(clave)

  const id = `n${i++}`
  const page = await ctx.newPage()
  const red = new Set()
  page.on('request', r => { try { red.add(new URL(r.url()).hostname + new URL(r.url()).pathname.slice(0, 30)) } catch {} })

  const nodo = { id, tipo: null, url: job.url, url_final: null, redirects: [], via: job.via, profundidad: job.prof }
  try {
    const resp = await page.goto(job.url, { waitUntil: 'domcontentloaded', timeout: TIMEOUT })
    await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {})
    await page.waitForTimeout(1500)
    await cerrarBanners(page)
    await page.waitForTimeout(300)

    const cadena = []
    for (let r = resp?.request(); r; r = r.redirectedFrom()) cadena.unshift(r.url())
    nodo.redirects = cadena.length > 1 ? cadena : []
    nodo.url_final = page.url()

    const e = await extraer(page)
    Object.assign(nodo, {
      titulo: e.titulo, h1: e.h1, meta: e.meta,
      formulario: e.formulario, precios: e.precios,
      precio_visible: precioProbable(e.precios), precios_todos: e.precios,
      precio_ancla: e.precio_ancla,
      urgencia: e.urgencia, vsl: e.vsl, texto: e.texto,
    })

    const enc = new Set(), tools = new Set()
    for (const u of red) for (const [re, nombre, clase] of HUELLAS)
      if (re.test(u)) (clase === 'pixel' ? enc : tools).add(nombre)
    nodo.pixeles = [...enc]; nodo.herramientas = [...tools]

    const utilizable = x => x.href && norm(x.href) !== clave
                          && !RUIDO.test(x.href) && !RUIDO_TXT.test(x.texto)
    const cta = e.clicables.find(x => utilizable(x) && ACCION.test(x.texto))
             || e.clicables.find(utilizable)
    nodo.cta_principal = cta ? { texto: cta.texto, destino: abs(cta.href, page.url()) } : null
    nodo.clicables = e.clicables.slice(0, 8).map(x => ({ texto: x.texto, destino: x.href }))

    nodo.tipo = tipoNodo(nodo)   // el CTA ya esta puesto: su texto clasifica mejor que nada

    const captura = path.join(OUT, `${id}.jpg`)
    await page.screenshot({ path: captura, fullPage: true, type: 'jpeg', quality: 68 }).catch(async () =>
      page.screenshot({ path: captura, type: 'jpeg', quality: 68 }).catch(() => {}))
    if (fs.existsSync(captura)) nodo.captura = captura

    if (job.padre) aristas.push({ de: job.padre, a: id, via: job.via })

    if (job.prof < DEPTH && nodo.tipo !== 'dm') {   // el DM es terminal: ahi se observa y se para
      const siguientes = []
      if (nodo.cta_principal?.destino) siguientes.push({ url: nodo.cta_principal.destino, via: `CTA "${cta.texto}"` })
      for (const u of e.salientes) {
        if (siguientes.length >= RAMAS) break
        if (norm(u) === clave || vistos.has(norm(u))) continue
        if (RUIDO.test(u)) continue
        if (host(u) === host(page.url()) && new URL(u).pathname.length < 3) continue
        siguientes.push({ url: u, via: 'enlace saliente' })
      }
      for (const s of siguientes.slice(0, RAMAS)) cola.push({ ...s, prof: job.prof + 1, padre: id })
    }
    console.log(`  [${nodos.length + 1}] ${nodo.tipo.padEnd(12)} ${host(nodo.url_final)}${nodo.precio_visible ? '  ' + nodo.precio_visible : ''}${nodo.herramientas.length ? '  · ' + nodo.herramientas.join(', ') : ''}`)
  } catch (err) {
    nodo.error = String(err).split('\n')[0].slice(0, 160)
    nodo.tipo = 'inaccesible'
    console.log(`  [${nodos.length + 1}] ✗ ${host(job.url)} — ${nodo.error}`)
  }
  nodos.push(nodo)
  await page.close()
}

await navegador.close()

// las puertas de DM no dejan rastro en el navegador, pero son el primer nodo real
const sinRastrear = []
const dm = [...new Set((d.piezas || []).map(p => p.dm_keyword).filter(Boolean))]
if (dm.length) sinRastrear.push({ motivo: 'el embudo empieza en un DM', detalle: `palabras clave: ${dm.join(', ')}` })
for (const a of d.anuncios || []) if (!a.destino) { sinRastrear.push({ motivo: 'anuncio sin destino (lead-gen nativo o trafico a DM)', detalle: a.id }); break }

d.embudo = { ...(d.embudo || {}), nodos, aristas, sin_rastrear: sinRastrear, arquetipo: (d.embudo || {}).arquetipo || null }
d.fuentes = [...(d.fuentes || []), { que: 'embudo/nodos', como: 'playwright chromium', cuando: new Date().toISOString(), n: nodos.length, coste_usd: 0, fiabilidad: 'alta', notas: null }]
fs.writeFileSync(DOSSIER, JSON.stringify(d, null, 2))

const tipos = {}; for (const n of nodos) tipos[n.tipo] = (tipos[n.tipo] || 0) + 1
console.log(`  ✓ ${nodos.length} nodos → ${DOSSIER}`)
console.log(`    ${Object.entries(tipos).map(([k, v]) => `${k}:${v}`).join('  ')}`)
if (sinRastrear.length) console.log(`  ⚑ ${sinRastrear.map(s => s.motivo).join(' · ')}`)
