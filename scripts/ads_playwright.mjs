#!/usr/bin/env node
/**
 * Meta Ads Library con Playwright. Gratis, sin token y sin gastar creditos de Apify.
 *
 *   node ads_playwright.mjs --resolver "nombre de la marca" --pais ES
 *   node ads_playwright.mjs --pagina 1234567890 --pais ES --max 150 --out raw/ads.json
 *   node ads_playwright.mjs --buscar "keto" --pais ES --max 100 --out raw/ads.json
 *   node ads_playwright.mjs --url "https://www.facebook.com/ads/library/?..." --out raw/ads.json
 *
 * La tecnica: NO se parsea el DOM, se intercepta el XHR. La biblioteca pinta desde
 * /ads/library/async/search_ads/, y esa respuesta es el mismo JSON que consume la
 * app: independiente del idioma, del maquetado y de los rediseños. El DOM solo entra
 * como red de seguridad si el endpoint cambia de nombre.
 *
 * La salida va directa a ads_harvest.py, que ya busca cada campo por varias rutas.
 */
import fs from 'node:fs'
import path from 'node:path'
import { chromium } from 'playwright'

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > -1 ? process.argv[i + 1] : d }
const PAIS   = arg('pais', 'ES')
const MAX    = +arg('max', 100)
const OUT    = arg('out', 'raw/ads.json')
const ESTADO = arg('estado', 'all')          // all | active | inactive
const MEDIA  = arg('media', 'all')           // all | image | video | meme
const LENTO  = process.argv.includes('--lento')

const BASE = 'https://www.facebook.com/ads/library/'
// Meta antepone un prefijo anti-hijacking y a veces concatena varios JSON por lineas
const desJSON = t => {
  const limpio = t.replace(/^\s*for ?\(;;\);/, '')
  try { return JSON.parse(limpio) } catch {}
  return limpio.split('\n').filter(Boolean).map(l => { try { return JSON.parse(l) } catch { return null } }).filter(Boolean)
}
// La biblioteca migro de /ads/library/async/search_ads/ a /api/graphql/. Se aceptan
// las dos y se filtra por contenido, que aguanta mejor el proximo cambio de ruta.
const ES_LOTE = u => /\/api\/graphql|\/ads\/library\/async\/search_ads/.test(u)

function construirURL () {
  if (arg('url')) return arg('url')
  const p = new URLSearchParams({ active_status: ESTADO, ad_type: 'all', country: PAIS,
                                  media_type: MEDIA })
  if (arg('pagina')) p.set('view_all_page_id', arg('pagina'))
  else if (arg('buscar')) { p.set('q', arg('buscar')); p.set('search_type', 'keyword_unordered') }
  else { console.error('  ! hace falta --pagina, --buscar, --url o --resolver'); process.exit(1) }
  return BASE + '?' + p
}

async function banners (page) {
  for (const el of (await page.$$('div[role="button"], button')).slice(0, 60)) {
    const t = ((await el.innerText().catch(() => '')) || '').trim().toLowerCase()
    if (/^(rechazar|decline|only allow essential|solo.*esencial|permitir solo)/.test(t)) {
      await el.click({ timeout: 2000 }).catch(() => {}); await page.waitForTimeout(800); return
    }
  }
  for (const el of (await page.$$('div[role="button"], button')).slice(0, 60)) {
    const t = ((await el.innerText().catch(() => '')) || '').trim().toLowerCase()
    if (/^(allow all|aceptar|accept|permitir todas)/.test(t)) {
      await el.click({ timeout: 2000 }).catch(() => {}); await page.waitForTimeout(800); return
    }
  }
}

/** Encuentra el page_id de una marca a partir de su nombre, via el typeahead. */
async function resolver (ctx, nombre) {
  const page = await ctx.newPage()
  const sugerencias = []
  page.on('response', async r => {
    if (!/typeahead|\/api\/graphql/.test(r.url())) return
    try {
      const j = desJSON(await r.text())
      const buscar = o => { if (!o || typeof o !== 'object') return
        if (o.page_id || o.pageID) sugerencias.push({
          id: String(o.page_id || o.pageID), nombre: o.name || o.page_name,
          verificada: o.verification || null, categoria: o.category || null,
          likes: o.likes ?? null })
        for (const v of Object.values(o)) buscar(v) }
      buscar(j)
    } catch {}
  })
  await page.goto(BASE + `?active_status=all&ad_type=all&country=${PAIS}`,
                  { waitUntil: 'domcontentloaded', timeout: 45000 })
  await banners(page)
  const caja = await page.$('input[type="search"], input[placeholder]')
  if (caja) { await caja.click(); await caja.type(nombre, { delay: 90 }); await page.waitForTimeout(3500) }
  await page.close()

  const vistos = new Set()
  const unicas = sugerencias.filter(s => s.id && !vistos.has(s.id) && vistos.add(s.id))
  if (!unicas.length) {
    console.log(`  ! sin sugerencias para "${nombre}".`)
    console.log('    Prueba a mano: abre la Ads Library, busca la marca y copia el')
    console.log('    view_all_page_id de la URL. Tambien vale el ID de su pagina de Facebook.')
    return
  }
  console.log(`\n  Paginas encontradas para "${nombre}":\n`)
  for (const s of unicas.slice(0, 10))
    console.log(`    ${s.id.padEnd(18)} ${s.nombre || ''}${s.categoria ? '  · ' + s.categoria : ''}`)
  console.log(`\n  Relanza con:  node ads_playwright.mjs --pagina ${unicas[0].id} --pais ${PAIS} --max ${MAX}\n`)
}

/** Red de seguridad: si el endpoint cambia de nombre, al menos saca lo del DOM. */
async function desdeDOM (page) {
  return page.evaluate(() => {
    const RE_ID = /(?:Library ID|Identificador de la biblioteca|ID de la biblioteca)[:\s]*(\d{6,})/i
    const RE_INI = /(?:Started running on|Se empez[oó] a publicar el|Empez[oó] a publicarse el)\s+([^\n·]+)/i
    const RE_VAR = /(\d+)\s+(?:ads use this creative|anuncios usan esta creatividad|anuncios con esta)/i
    const salida = []
    for (const el of document.querySelectorAll('div')) {
      const t = el.innerText || ''
      if (!RE_ID.test(t) || t.length > 4000) continue
      if ([...el.querySelectorAll('div')].some(h => RE_ID.test(h.innerText || ''))) continue
      const id = t.match(RE_ID)[1]
      const enlace = [...el.querySelectorAll('a[href]')]
        .map(a => a.href).find(h => !/facebook\.com\/ads\/library/.test(h))
      salida.push({
        adArchiveID: id,
        startDateFormatted: (t.match(RE_INI) || [])[1]?.trim() || null,
        collationCount: +((t.match(RE_VAR) || [])[1] || 1),
        isActive: /\bActive\b|\bActivo\b/i.test(t),
        snapshot: {
          body: { text: t.split('\n').filter(l => l.length > 45).slice(0, 3).join(' ') || null },
          link_url: enlace || null,
          videos: [...el.querySelectorAll('video')].map(v => ({
            video_sd_url: v.src || v.querySelector('source')?.src || null,
            video_preview_image_url: v.poster || null })).filter(v => v.video_sd_url || v.video_preview_image_url),
          images: [...el.querySelectorAll('img')].filter(i => i.naturalWidth > 200)
            .map(i => ({ original_image_url: i.src })),
        },
        _origen: 'dom',
      })
    }
    return salida
  })
}

// ------------------------------------------------------------------- main
const navegador = await chromium.launch({ headless: !LENTO, slowMo: LENTO ? 250 : 0 })
const ctx = await navegador.newContext({
  viewport: { width: 1440, height: 1000 }, locale: 'en-US',
  userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
})

if (arg('resolver')) { await resolver(ctx, arg('resolver')); await navegador.close(); process.exit(0) }

const url = construirURL()
const page = await ctx.newPage()
const anuncios = new Map()
let lotes = 0

page.on('response', async r => {
  if (!ES_LOTE(r.url())) return
  let txt; try { txt = await r.text() } catch { return }
  if (!txt.includes('ad_archive_id') && !txt.includes('adArchiveID')) return
  let j; try { j = desJSON(txt) } catch { return }
  lotes++
  const recoger = o => {
    if (!o || typeof o !== 'object') return
    if (Array.isArray(o)) return o.forEach(recoger)
    const id = o.ad_archive_id || o.adArchiveID
    if (id && o.snapshot) anuncios.set(String(id), o)
    else Object.values(o).forEach(recoger)
  }
  recoger(j?.payload ?? j)   // /async/ envuelve en payload; graphql no
})

console.log(`  · ${url}`)
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 })
await banners(page)
await page.waitForTimeout(4000)

let sinCambio = 0, previo = 0
while (anuncios.size < MAX && sinCambio < 4) {
  await page.mouse.wheel(0, 6000)
  await page.waitForTimeout(2200)
  if (anuncios.size === previo) sinCambio++
  else { sinCambio = 0; process.stdout.write(`\r  · ${anuncios.size} anuncios…   `) }
  previo = anuncios.size
}
process.stdout.write('\r')

let items = [...anuncios.values()].slice(0, MAX)
let origen = 'xhr'
if (!items.length) {
  console.log('  · el endpoint no devolvio nada — probando el DOM')
  items = (await desdeDOM(page)).slice(0, MAX)
  origen = 'dom'
}

const captura = path.join(path.dirname(OUT), 'ads_library.jpg')
fs.mkdirSync(path.dirname(OUT), { recursive: true })
await page.screenshot({ path: captura, type: 'jpeg', quality: 60 }).catch(() => {})
await navegador.close()

if (!items.length) {
  console.log('\n  ! cero anuncios. Las causas casi siempre son estas tres:')
  console.log('    1. El page_id no es el correcto  → node ads_playwright.mjs --resolver "nombre"')
  console.log(`    2. No anuncian en ${PAIS}  → prueba --pais MX / AR / CO / US`)
  console.log('    3. Meta pidio consentimiento y tapo la pagina  → repite con --lento y miralo')
  process.exit(2)
}

fs.writeFileSync(OUT, JSON.stringify(items, null, 2))
const activos = items.filter(a => (a.is_active ?? a.isActive) !== false).length
console.log(`  ✓ ${items.length} anuncios (${activos} activos) via ${origen}, ${lotes} lotes → ${OUT}`)
console.log(`  → python3 ads_harvest.py --entrada ${OUT} --dossier dossier.json --descargar --fiabilidad ${origen === 'xhr' ? 'alta' : 'media'}`)
