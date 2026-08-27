#!/usr/bin/env python3
"""Normaliza al dossier lo que devuelve Apify (o Playwright) para Instagram.

  python3 ig_harvest.py --entrada raw/instagram.json --dossier dossier.json --descargar

La entrada es el JSON crudo tal cual sale de apify/instagram-scraper,
apify/instagram-profile-scraper o del respaldo con Playwright: se detecta la forma
sola. Ver references/instagram.md.

--descargar baja los videos EN EL ACTO: las URL del CDN de IG caducan en horas y
si esperas al pipeline de medios te encuentras con enlaces muertos.
"""
from __future__ import annotations

import argparse, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def tipo_de(it: dict) -> str:
    t = (it.get("type") or "").lower()
    prod = (it.get("productType") or "").lower()
    if t == "sidecar" or it.get("childPosts"):
        return "carrusel"
    if t == "video" or it.get("videoUrl"):
        return "reel" if prod in ("clips", "reels", "") else "video"
    return "imagen"


def es_perfil(it: dict) -> bool:
    return bool(it.get("username")) and not it.get("shortCode") and not it.get("shortcode")


def a_pieza(it: dict) -> dict:
    codigo = it.get("shortCode") or it.get("shortcode") or it.get("code") or it.get("id")
    cap = it.get("caption") or ""
    views = c.limpio(it.get("videoPlayCount")) or c.limpio(it.get("videoViewCount"))
    hijos = it.get("childPosts") or []
    return {
        "id": f"ig_{codigo}",
        "plataforma": "instagram",
        "tipo": tipo_de(it),
        "url": it.get("url") or f"https://www.instagram.com/p/{codigo}/",
        "fecha": c.a_iso(it.get("timestamp") or it.get("taken_at")),
        "titulo": None,
        "caption": cap,
        "hashtags": it.get("hashtags") or c.hashtags(cap),
        "duracion_s": it.get("videoDuration"),
        "metricas": {"views": views,
                     "likes": c.limpio(it.get("likesCount")),
                     "comments": c.limpio(it.get("commentsCount")),
                     "shares": None, "saves": None},
        "media": {"video": None, "thumb": it.get("displayUrl"),
                  "video_url_cdn": it.get("videoUrl"),
                  "slides": [h.get("displayUrl") for h in hijos] or None,
                  "frames_hook": [], "frames_escena": []},
        "transcripcion": None,
        "hook": None,
        "estructura": [],
        "enlaces": c.urls(cap),
        "dm_keyword": c.dm_keyword(cap),
        "cta": None,
        "patrocinado": bool(it.get("isSponsored")),
        "comentarios_muestra": [
            {"autor": x.get("ownerUsername"), "txt": x.get("text")}
            for x in (it.get("latestComments") or [])[:12]],
        "notas": None,
    }


def a_perfil(it: dict) -> dict:
    return {
        "plataforma": "instagram",
        "handle": it.get("username"),
        "url": it.get("url") or f"https://www.instagram.com/{it.get('username')}/",
        "nombre": it.get("fullName"),
        "bio": it.get("biography"),
        "link_bio": it.get("externalUrl") or (it.get("externalUrls") or [{}])[0].get("url"),
        "verificado": it.get("verified"),
        "seguidores": c.limpio(it.get("followersCount")),
        "siguiendo": c.limpio(it.get("followsCount")),
        "n_piezas_totales": c.limpio(it.get("postsCount")),
        "n_piezas_cosechadas": None,
        "avatar_img": it.get("profilePicUrlHD") or it.get("profilePicUrl"),
    }


def descargar(url: str, destino: str) -> bool:
    if not url or os.path.exists(destino):
        return os.path.exists(destino)
    r = subprocess.run(["curl", "-sL", "--max-time", "120", "-A", UA,
                        "-o", destino, url], capture_output=True)
    ok = r.returncode == 0 and os.path.getsize(destino) > 20_000
    if not ok and os.path.exists(destino):
        os.remove(destino)
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True, nargs="+",
                    help="json crudo de Apify / Playwright")
    ap.add_argument("--dossier", default="dossier.json")
    ap.add_argument("--media", default="media")
    ap.add_argument("--descargar", action="store_true",
                    help="baja los videos ya (las URL del CDN caducan)")
    ap.add_argument("--coste", type=float, default=0.0)
    ap.add_argument("--fiabilidad", default="alta", choices=["alta", "media", "baja"])
    a = ap.parse_args()

    items = []
    for ruta in a.entrada:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        items.extend(datos if isinstance(datos, list) else datos.get("items", [datos]))

    d = c.cargar(a.dossier)
    piezas = [a_pieza(x) for x in items if not es_perfil(x)]
    perfiles = [a_perfil(x) for x in items if es_perfil(x)]

    # con addParentData los posts arrastran datos del perfil; si no vino perfil suelto,
    # se reconstruye desde el primer post para no quedarse sin seguidores
    if not perfiles and piezas:
        primero = next((x for x in items if x.get("ownerUsername")), None)
        if primero:
            perfiles = [{
                "plataforma": "instagram", "handle": primero.get("ownerUsername"),
                "url": f"https://www.instagram.com/{primero.get('ownerUsername')}/",
                "nombre": primero.get("ownerFullName"),
                "bio": None, "link_bio": None, "verificado": None,
                "seguidores": c.limpio(primero.get("followersCount")),
                "siguiendo": None, "n_piezas_totales": None,
                "n_piezas_cosechadas": len(piezas), "avatar_img": None}]

    if a.descargar:
        os.makedirs(a.media, exist_ok=True)
        bajados = 0
        for p in piezas:
            cdn = (p.get("media") or {}).get("video_url_cdn")
            if not cdn:
                continue
            destino = os.path.join(a.media, f"{p['id']}.mp4")
            if descargar(cdn, destino):
                p["media"]["video"] = destino
                bajados += 1
        print(f"  · {bajados}/{sum(1 for p in piezas if p['media'].get('video_url_cdn'))} "
              f"videos descargados")

    for p in perfiles:
        p["n_piezas_cosechadas"] = len(piezas)
    c.fundir(d, "perfiles", perfiles, id_key="url")
    nuevas = c.fundir(d, "piezas", piezas)
    if perfiles:
        d["competidor"]["handles"]["instagram"] = perfiles[0]["handle"]

    c.calcular_indices(d["piezas"])
    c.calcular_er(d["piezas"],
                  {p["plataforma"]: p.get("seguidores") for p in d["perfiles"]})

    sin_views = sum(1 for p in piezas if (p["metricas"]["views"] is None
                                          and p["tipo"] in ("reel", "video")))
    c.fuente(d, "instagram/piezas", "apify/instagram-scraper" if a.fiabilidad == "alta"
             else "playwright", len(piezas), a.coste, a.fiabilidad,
             f"{sin_views} videos sin views" if sin_views else None)
    c.guardar(d, a.dossier)

    dm = sorted({p["dm_keyword"] for p in piezas if p.get("dm_keyword")})
    print(f"  ✓ {len(piezas)} piezas ({nuevas} nuevas), {len(perfiles)} perfil(es) → {a.dossier}")
    if dm:
        print(f"  ⚑ puertas de DM detectadas: {', '.join(dm)} — el embudo empieza ahi")
    for p in [x for x in sorted(d["piezas"], key=lambda p: p.get("rango") or 9999)
              if x["plataforma"] == "instagram"][:5]:
        print(f"    {p.get('indice')}x  {(p.get('caption') or '')[:58].replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
