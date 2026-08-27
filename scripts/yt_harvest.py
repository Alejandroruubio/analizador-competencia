#!/usr/bin/env python3
"""Cosecha YouTube con yt-dlp y lo normaliza al dossier.

  python3 yt_harvest.py @handle --dossier dossier.json --limit 60
  python3 yt_harvest.py @handle --dossier dossier.json --all --raw raw/

Modo plano primero para dimensionar (instantaneo, sin views), luego dump completo
sobre la porcion elegida. Videos y shorts se cosechan por separado porque no
compiten por la misma metrica. Ver references/youtube.md.
"""
from __future__ import annotations

import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

TABS = {"videos": "video", "shorts": "short"}
TROZO = 15  # items por proceso de yt-dlp


def canal(handle: str) -> str:
    h = handle.strip().rstrip("/")
    if h.startswith("http"):
        return h.split("/videos")[0].split("/shorts")[0]
    if not h.startswith("@"):
        h = "@" + h
    return f"https://www.youtube.com/{h}"


def corre(args: list[str], timeout=900) -> list[dict]:
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    out = []
    for linea in p.stdout.splitlines():
        linea = linea.strip()
        if linea.startswith("{"):
            try:
                out.append(json.loads(linea))
            except json.JSONDecodeError:
                pass
    if not out and p.returncode != 0:
        print(f"  ! yt-dlp: {p.stderr.strip().splitlines()[-1] if p.stderr.strip() else p.returncode}",
              file=sys.stderr)
    return out


def listar(url: str) -> list[dict]:
    return corre(["yt-dlp", "--flat-playlist", "--dump-json",
                  "--ignore-errors", "--no-warnings", url], timeout=180)


def detallar(url: str, total: int) -> list[dict]:
    """Trocea el rango y lanza varios yt-dlp a la vez: ~4x mas rapido."""
    rangos = [f"{i+1}-{min(i+TROZO, total)}" for i in range(0, total, TROZO)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        lotes = ex.map(lambda r: corre(
            ["yt-dlp", "--dump-json", "--no-download", "--ignore-errors",
             "--no-warnings", "--playlist-items", r, url]), rangos)
    return [v for lote in lotes for v in lote]


def a_pieza(v: dict, tipo: str) -> dict:
    desc = v.get("description") or ""
    return {
        "id": f"yt_{v.get('id')}",
        "plataforma": "youtube",
        "tipo": tipo,
        "url": v.get("webpage_url") or f"https://www.youtube.com/watch?v={v.get('id')}",
        "fecha": c.a_iso(v.get("timestamp") or v.get("upload_date")),
        "titulo": v.get("title"),
        "caption": desc,
        "hashtags": c.hashtags(desc) or (v.get("tags") or [])[:15],
        "duracion_s": v.get("duration"),
        "metricas": {"views": c.limpio(v.get("view_count")),
                     "likes": c.limpio(v.get("like_count")),
                     "comments": c.limpio(v.get("comment_count")),
                     "shares": None, "saves": None},
        "media": {"video": None, "thumb": v.get("thumbnail"),
                  "frames_hook": [], "frames_escena": []},
        "transcripcion": None,
        "hook": None,
        "estructura": [],
        "capitulos": [{"t0": ch.get("start_time"), "titulo": ch.get("title")}
                      for ch in (v.get("chapters") or [])],
        "enlaces": c.urls(desc),
        "dm_keyword": c.dm_keyword(desc),
        "cta": None,
        "notas": None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("handle")
    ap.add_argument("--dossier", default="dossier.json")
    ap.add_argument("--limit", type=int, default=60, help="por pestaña")
    ap.add_argument("--all", action="store_true", help="el perfil entero")
    ap.add_argument("--raw", default="raw", help="carpeta del json crudo")
    ap.add_argument("--no-shorts", action="store_true")
    a = ap.parse_args()

    base = canal(a.handle)
    d = c.cargar(a.dossier)
    os.makedirs(a.raw, exist_ok=True)

    tabs = {k: v for k, v in TABS.items() if not (a.no_shorts and k == "shorts")}
    piezas, crudo, perfil = [], [], None

    for tab, tipo in tabs.items():
        url = f"{base}/{tab}"
        plano = listar(url)
        if not plano:
            print(f"  · {tab}: vacio o inaccesible")
            continue
        total = len(plano) if a.all else min(a.limit, len(plano))
        print(f"  · {tab}: {len(plano)} en el canal, cosechando {total} "
              f"(~{total * 2.5 / 4:.0f}s)")

        vids = detallar(url, total)
        crudo.extend(vids)
        piezas.extend(a_pieza(v, tipo) for v in vids)
        if vids and perfil is None:
            v = vids[0]
            perfil = {
                "plataforma": "youtube",
                "handle": v.get("uploader_id") or a.handle,
                "url": v.get("channel_url") or base,
                "nombre": v.get("channel") or v.get("uploader"),
                "bio": None, "link_bio": None, "verificado": None,
                "seguidores": v.get("channel_follower_count"),
                "siguiendo": None,
                "n_piezas_totales": len(plano),
                "n_piezas_cosechadas": total,
                "avatar_img": None,
            }

    if not piezas:
        print("  ! nada cosechado de YouTube", file=sys.stderr)
        return 1

    with open(os.path.join(a.raw, "youtube.json"), "w", encoding="utf-8") as f:
        json.dump(crudo, f, ensure_ascii=False, indent=2)

    if perfil:
        c.fundir(d, "perfiles", [perfil], id_key="url")
        d["competidor"]["handles"]["youtube"] = perfil["handle"]
    nuevas = c.fundir(d, "piezas", piezas)

    c.calcular_indices(d["piezas"])
    c.calcular_er(d["piezas"],
                  {p["plataforma"]: p.get("seguidores") for p in d["perfiles"]})
    c.fuente(d, "youtube/piezas", "yt-dlp", len(piezas), 0.0, "alta")
    c.guardar(d, a.dossier)

    top = [p for p in sorted(d["piezas"], key=lambda p: p.get("rango") or 9999)
           if p["plataforma"] == "youtube"][:5]
    print(f"  ✓ {len(piezas)} piezas ({nuevas} nuevas) → {a.dossier}")
    for p in top:
        print(f"    {p.get('indice')}x  {(p.get('titulo') or '')[:58]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
