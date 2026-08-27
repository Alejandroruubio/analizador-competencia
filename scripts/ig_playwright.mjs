#!/usr/bin/env node
/**
 * Instagram con Playwright. Gratis, sin token y sin gastar creditos de Apify.
 *
 *   node ig_playwright.mjs --handle marca --max 60 --out raw/instagram.json
 *   node ig_playwright.mjs --handle marca --perfil-chrome "$HOME/Library/Application Support/Google/Chrome/Default"
 *
 * Misma tecnica que en la Ads Library: NO se parsea el HTML, se intercepta el XHR.
 * El feed se pinta desde el GraphQL interno de IG, y esa respuesta es el mismo JSON
 * que consume la app — independiente del idioma y del maquetado.
 *
 * SIN SESION: sale el PERFIL —seguidores, bio y, sobre todo, el link de la bio, que
 * es la primera semilla del embudo— pero no el grid: IG lo esconde tras el muro de
 * login. Para las piezas hace falta sesion propia o Apify. El perfil solo ya vale:
 * con el link de la bio el rastreo del embudo arranca igual.
 * CON SESION: se le pasa un perfil de Chrome del PROPIO usuario que ya tenga IG
 * abierto. Eso es el usuario usando su sesion, no saltarse un login: aqui no se
 * introducen credenciales, no se crea ninguna cuenta y no se toca ningun perfil
 * privado. Si el perfil es privado, el script para.
 *
 * La salida imita los nombres de campo de apify/instagram-scraper para que
 * ig_harvest.py la consuma sin cambiar nada.
 */
import fs from 'node:fs'
import path from 'node:path'
import { chromium } from 'playwright'

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > -1 ? process.argv[i + 1] : d }
const HANDLE = (arg('handle') || '').replace(/^@/, '').replace(/\/$/, '')
const MAX    = +arg('max', 60)
const OUT    = arg('out', 'raw/instagram.json')
const PERFIL = arg('perfil-chrome', process.env.CHROME_PROFILE_DIR || null)
const LENTO  = process.argv.includes('--lento')

if (!HANDLE) { console.error('  ! falta --handle'); process.exit(1) }

const piezas = new Map()
let perfil = null

/** IG usa dos formas segun la ruta; se aceptan las dos y se normalizan a una. */
function normaliza (o) {
  const codigo = o.code || o.shortcode
  const ts = o.taken_at || o.taken_at_timestamp
  if (!codigo || !ts) return null

  const tipoMedia = o.media_type ?? (o.__typename === 'GraphSidecar' ? 8
                    : o.__typename === 'GraphVideo' ? 2 : 1)
  const carrusel = o.carousel_media || o.edge_sidecar_to_children?.edges?.map(e => e.node)
  const video = o.video_versions?.[0]?.url || o.video_url || null
  const img = o.image_versions2?.candidates?.[0]?.url || o.display_url || o.display_uri || null
  const cap = o.caption?.text ?? o.edge_media_to_caption?.edges?.[0]?.node?.text ?? ''

  return {
    shortCode: codigo,
    url: `https://www.instagram.com/p/${codigo}/`,
    type: tipoMedia === 8 || carrusel ? 'Sidecar' : (tipoMedia === 2 || video ? 'Video' : 'Image'),
    productType: o.product_type || (o.__typename === 'GraphVideo' ? 'clips' : 'feed'),
    caption: cap,
    timestamp: new Date(ts * 1000).toISOString(),
    likesCount: o.like_count ?? o.edge_media_preview_like?.count ?? o.edge_liked_by?.count ?? null,
    commentsCount: o.comment_count ?? o.edge_media_to_comment?.count ?? null,
    videoPlayCount: o.play_count ?? o.ig_play_count ?? null,
    videoViewCount: o.view_count ?? o.video_view_count ?? null,
    videoDuration: o.video_duration ?? null,
    videoUrl: video,
    displayUrl: img,
    isSponsored: !!(o.is_paid_partnership || o.sponsor_tags),
    ownerUsername: o.user?.username || o.owner?.username || HANDLE,
    ownerFullName: o.user?.full_name || o.owner?.full_name || null,
    childPosts: (carrusel || []).map(h => ({
      displayUrl: h.image_versions2?.candidates?.[0]?.url || h.display_url || null,
      videoUrl: h.video_versions?.[0]?.url || h.video_url || null })),
    latestComments: (o.preview_comments || o.edge_media_to_comment?.edges?.map(e => e.node) || [])
      .slice(0, 12).map(cm => ({ ownerUsername: cm.user?.username || cm.owner?.username,
                                 text: cm.text })),
    _origen: 'playwright',
  }
}

function rastrea (o, prof = 0) {
  if (!o || typeof o !== 'object' || prof > 14) return
  if (Array.isArray(o)) return o.forEach(x => rastrea(x, prof + 1))
  const p = normaliza(o)
  if (p) piezas.set(p.shortCode, p)
  if (!perfil && (o.username === HANDLE || o.username?.toLowerCase() === HANDLE.toLowerCase())
      && (o.follower_count != null || o.edge_followed_by || o.biography != null)) {
    perfil = {
      username: o.username,
      fullName: o.full_name || null,
      biography: o.biography || null,
      externalUrl: o.external_url || o.bio_links?.[0]?.url || null,
      followersCount: o.follower_count ?? o.edge_followed_by?.count ?? null,
      followsCount: o.following_count ?? o.edge_follow?.count ?? null,
      postsCount: o.media_count ?? o.edge_owner_to_timeline_media?.count ?? null,
      verified: o.is_verified ?? null,
      profilePicUrl: o.profile_pic_url_hd || o.profile_pic_url || null,
      privado: o.is_private ?? null,
      url: `https://www.instagram.com/${o.username}/`,
    }
  }
  for (const v of Object.values(o)) rastrea(v, prof + 1)
}

// -------------------------------------------------------------------- main
const opciones = { viewport: { width: 1280, height: 1000 }, locale: 'es-ES',
  userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36' }

let navegador = null, ctx
if (PERFIL) {
  console.log(`  · usando la sesion de Chrome de ${path.basename(PERFIL)}`)
  ctx = await chromium.launchPersistentContext(PERFIL, { headless: !LENTO, channel: 'chrome', ...opciones })
} else {
  console.log('  · sin sesion: se saca el perfil (seguidores, bio y link) pero no el grid')
  navegador = await chromium.launch({ headless: !LENTO })
  ctx = await navegador.newContext(opciones)
}

const page = ctx.pages()[0] || await ctx.newPage()
page.on('response', async r => {
  const u = r.url()
  if (!/\/graphql\/query|\/api\/v1\/(feed|users)\//.test(u)) return
  let t; try { t = await r.text() } catch { return }
  if (!/taken_at|shortcode/.test(t)) return
  try { rastrea(JSON.parse(t)) } catch {}
})

await page.goto(`https://www.instagram.com/${HANDLE}/`, { waitUntil: 'domcontentloaded', timeout: 60000 })
await page.waitForTimeout(4000)

// el JSON del servidor viene incrustado en la primera carga; ahi esta el perfil
try {
  const guiones = await page.$$eval('script[type="application/json"]', ns => ns.map(n => n.textContent))
  for (const g of guiones) { try { rastrea(JSON.parse(g)) } catch {} }
} catch {}

if (perfil?.privado) {
  console.log(`  ! @${HANDLE} es una cuenta privada. Aqui se para: solo se analizan perfiles publicos.`)
  await (navegador || ctx).close(); process.exit(3)
}

let sinCambio = 0, previo = 0
while (piezas.size < MAX && sinCambio < 5) {
  await page.mouse.wheel(0, 5000)
  await page.waitForTimeout(2400)
  if (piezas.size === previo) sinCambio++
  else { sinCambio = 0; process.stdout.write(`\r  · ${piezas.size} piezas…   `) }
  previo = piezas.size
  if (await page.$('input[name="password"]')) {
    console.log('\n  ! IG ha puesto el muro de login. Hasta aqui llega sin sesion.')
    break
  }
}
process.stdout.write('\r')
await (navegador || ctx).close()

const items = [...piezas.values()].slice(0, MAX)
if (perfil) { perfil.postsCount ??= null; items.unshift(perfil) }

const nPiezas = items.length - (perfil ? 1 : 0)

if (!items.length) {
  console.log(`  ! ni perfil ni piezas de @${HANDLE}. Revisa el handle: ¿existe y es publico?`)
  process.exit(2)
}

fs.mkdirSync(path.dirname(OUT), { recursive: true })
fs.writeFileSync(OUT, JSON.stringify(items, null, 2))
console.log(`  ✓ ${nPiezas} piezas${perfil ? ' + perfil' : ''} → ${OUT}`)

if (perfil) console.log(`    @${perfil.username} · ${perfil.followersCount?.toLocaleString('es-ES') ?? '?'} seguidores`
  + (perfil.externalUrl ? `\n    ⚑ link de la bio: ${perfil.externalUrl}  — primera semilla del embudo` : ''))

if (!nPiezas) {
  console.log('\n  El grid esta detras del muro de login. Para las piezas, dos caminos:')
  console.log('    · GRATIS — tu propia sesion de Chrome (cierra Chrome antes, Playwright no abre un perfil en uso):')
  console.log(`      node ig_playwright.mjs --handle ${HANDLE} --perfil-chrome "$HOME/Library/Application Support/Google/Chrome/Default"`)
  console.log('    · DE PAGO — apify/instagram-scraper, ~0,0027 $ por pieza (60 piezas ≈ 0,16 $)')
  console.log('\n  Mientras tanto el perfil ya sirve: con el link de la bio el embudo se rastrea igual.')
} else {
  const conViews = items.filter(x => x.videoPlayCount || x.videoViewCount).length
  if (conViews === 0) console.log('  ⚑ ninguna trae reproducciones: el ranking saldra por interacciones, mas flojo')
  console.log(`  → python3 ig_harvest.py --entrada ${OUT} --dossier dossier.json --descargar --fiabilidad media`)
}
