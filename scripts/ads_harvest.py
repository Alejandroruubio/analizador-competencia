#!/usr/bin/env python3
"""Normaliza al dossier lo que devuelve la Meta Ads Library.

  python3 ads_harvest.py --entrada raw/ads.json --dossier dossier.json --descargar

Acepta la salida de apify/facebook-ads-scraper, de los actores alternativos y del
respaldo con Playwright: los nombres de campo bailan entre versiones, asi que cada
dato se busca por varias rutas. Ver references/meta-ads.md.

Aqui se calculan las dos metricas que de verdad importan y que la biblioteca no da
masticadas: dias activo y numero de variantes.
"""
from __future__ import annotations

import argparse, json, os, re, subprocess, sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

DIAS_GANADOR = 45
VARIANTES_GANADOR = 5
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def pick(obj, *rutas, default=None):
    """Primer valor no vacio entre varias rutas 'a.b.c'. Los actores cambian nombres."""
    for ruta in rutas:
        cur = obj
        for parte in ruta.split("."):
            if isinstance(cur, list):
                cur = cur[0] if cur else None
            if not isinstance(cur, dict):
                cur = None
                break
            cur = cur.get(parte)
        if cur not in (None, "", [], {}):
            return cur
    return default


def dias_entre(inicio: str | None, fin: str | None) -> int | None:
    d0 = inicio and datetime.fromisoformat(inicio.replace("Z", "+00:00"))
    if not d0:
        return None
    d1 = (fin and datetime.fromisoformat(fin.replace("Z", "+00:00"))) or datetime.now(timezone.utc)
    return max(0, (d1 - d0).days)


def normaliza_copy(txt: str | None) -> str:
    t = re.sub(r"https?://\S+", "", (txt or "").lower())
    t = re.sub(r"[^\wáéíóúñü ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()[:150]


def a_anuncio(it: dict) -> dict:
    snap = it.get("snapshot") or it
    aid = str(pick(it, "adArchiveID", "ad_archive_id", "adArchiveId", "adId", "id") or "")
    inicio = c.a_iso(pick(it, "startDate", "start_date", "startDateFormatted",
                          "adDeliveryStartTime"))
    fin = c.a_iso(pick(it, "endDate", "end_date", "adDeliveryStopTime"))
    activo = pick(it, "isActive", "is_active", default=None)
    if activo is None:
        activo = fin is None
    dias = pick(it, "totalActiveTime")
    dias = int(dias / 86400) if isinstance(dias, (int, float)) and dias > 100000 \
        else dias_entre(inicio, fin if not activo else None)

    video = pick(snap, "videos.video_hd_url", "videos.video_sd_url",
                 "videos.videoHdUrl", "videoUrl")
    imagen = pick(snap, "images.original_image_url", "images.resized_image_url",
                  "videos.video_preview_image_url", "imageUrl", "thumbnailUrl")
    tarjetas = snap.get("cards") or []

    copy = pick(snap, "body.text", "body", "adText", "text", "primaryText", default="")
    if isinstance(copy, dict):
        copy = copy.get("text", "")
    destino = pick(snap, "link_url", "linkUrl", "caption", "destinationUrl",
                   "link", default=None) or pick(it, "linkUrl", "destination")
    if destino and not str(destino).startswith("http"):
        destino = None

    return {
        "id": f"ad_{aid}",
        "url": f"https://www.facebook.com/ads/library/?id={aid}" if aid else None,
        "estado": "activo" if activo else "inactivo",
        "inicio": inicio[:10] if inicio else None,
        "fin": fin[:10] if fin else None,
        "dias_activo": dias,
        "plataformas": [str(p).lower() for p in (pick(
            it, "publisherPlatform", "publisher_platform", "platforms", default=[]) or [])],
        "paises": pick(it, "targeted_or_reached_countries", "targetedCountries",
                       "countries", "reachedCountries", default=[]),
        "idiomas": pick(it, "languages", "content_languages", default=[]),
        "grupo": None,
        "n_variantes": pick(it, "collationCount", "collation_count", "adCount", default=1) or 1,
        "copy_primario": copy,
        "titular": pick(snap, "title", "titles", "headline", default=None),
        "descripcion": pick(snap, "link_description", "linkDescription", "description"),
        "cta": pick(snap, "cta_text", "ctaText", "cta_type", default=None),
        "destino": destino,
        "tipo_media": "video" if video else ("carrusel" if tarjetas else "imagen"),
        "media": {"video": None, "video_url_cdn": video, "thumb": imagen,
                  "frames_hook": [], "frames_escena": [],
                  "tarjetas": [{"titular": t.get("title"), "cuerpo": t.get("body"),
                                "destino": t.get("link_url"),
                                "img": t.get("original_image_url")}
                               for t in tarjetas] or None},
        "transcripcion": None,
        "gasto_ue": pick(it, "spend", "euSpend", default=None),
        "impresiones_ue": pick(it, "impressions_with_index.impressions_text", "impressions",
                               "impressionsWithIndex", "euImpressions", default=None),
        "alcance_ue": pick(it, "reachEstimate", "euTotalReach", default=None),
        "hook": None,
        "angulo": None,
        "ganador": False,
        "pagina": pick(it, "page_name", "pageName", "pageInfo.name", "snapshot.page_name"),
        # los anuncios dinamicos de catalogo traen plantillas sin resolver en el titular
        "dinamico": bool(pick(snap, "display_format") in ("DPA", "DCO")
                         or "{{" in str(pick(snap, "title", default=""))),
    }


def agrupar(anuncios: list[dict]) -> None:
    """Mismo copy o mismo destino = un solo angulo con presupuesto detras."""
    llaves: dict[str, str] = {}
    for a in anuncios:
        k = normaliza_copy(a.get("copy_primario")) or (a.get("destino") or a["id"])
        if k not in llaves:
            llaves[k] = f"g{len(llaves) + 1}"
        a["grupo"] = llaves[k]

    # cuantos ANUNCIOS hay en el grupo, no la suma de sus collation_count: cada
    # anuncio ya reporta el total de su colacion, sumarlos lo cuenta dos veces
    tam: dict[str, int] = {}
    for a in anuncios:
        tam[a["grupo"]] = tam.get(a["grupo"], 0) + 1
    for a in anuncios:
        variantes = max(a.get("n_variantes") or 1, tam[a["grupo"]])
        a["n_variantes"] = variantes
        # en los anuncios dinamicos de catalogo el numero de variantes es el tamaño
        # del feed de productos, no un test creativo: solo cuenta la longevidad
        a["ganador"] = bool((a.get("dias_activo") or 0) >= DIAS_GANADOR
                            or (variantes >= VARIANTES_GANADOR and not a.get("dinamico")))


def descargar(url, destino):
    if not url or os.path.exists(destino):
        return os.path.exists(destino)
    r = subprocess.run(["curl", "-sL", "--max-time", "120", "-A", UA, "-o", destino, url],
                       capture_output=True)
    ok = r.returncode == 0 and os.path.getsize(destino) > 20_000
    if not ok and os.path.exists(destino):
        os.remove(destino)
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True, nargs="+")
    ap.add_argument("--dossier", default="dossier.json")
    ap.add_argument("--media", default="media")
    ap.add_argument("--descargar", action="store_true")
    ap.add_argument("--coste", type=float, default=0.0)
    ap.add_argument("--fiabilidad", default="alta", choices=["alta", "media", "baja"])
    a = ap.parse_args()

    items = []
    for ruta in a.entrada:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        items.extend(datos if isinstance(datos, list) else datos.get("items", [datos]))

    anuncios = [a_anuncio(x) for x in items]
    anuncios = [x for x in anuncios if x["id"] != "ad_"]
    agrupar(anuncios)
    anuncios.sort(key=lambda x: -(x.get("dias_activo") or 0))

    if a.descargar:
        os.makedirs(a.media, exist_ok=True)
        n = 0
        for x in anuncios:
            cdn = x["media"].get("video_url_cdn")
            if not cdn:
                continue
            destino = os.path.join(a.media, f"{x['id']}.mp4")
            if descargar(cdn, destino):
                x["media"]["video"] = destino
                n += 1
        print(f"  · {n} videos de anuncios descargados")

    d = c.cargar(a.dossier)
    nuevos = c.fundir(d, "anuncios", anuncios)
    c.fuente(d, "meta-ads/anuncios",
             "apify/facebook-ads-scraper" if a.fiabilidad == "alta" else "playwright",
             len(anuncios), a.coste, a.fiabilidad)
    c.guardar(d, a.dossier)

    ganadores = [x for x in d["anuncios"] if x.get("ganador")]
    print(f"  ✓ {len(anuncios)} anuncios ({nuevos} nuevos), "
          f"{len({x['grupo'] for x in anuncios})} grupos → {a.dossier}")
    print(f"  ★ {len(ganadores)} ganadores (45+ dias o 5+ variantes):")
    for x in sorted(ganadores, key=lambda x: -(x.get("dias_activo") or 0))[:6]:
        print(f"    {str(x.get('dias_activo') or '?').rjust(4)}d ×{x['n_variantes']}  "
              f"{(x.get('copy_primario') or '')[:52].replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
