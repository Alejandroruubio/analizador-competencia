#!/usr/bin/env python3
"""Descarga, transcribe y despieza en frames los videos elegidos del dossier.

  python3 media_pipeline.py --dossier dossier.json --top 20 --ads 12

De uno en uno a proposito: en paralelo te comes el rate limit del CDN y calientas
la maquina para nada. Escribe media.video, frames_hook, frames_escena,
transcripcion y hook.texto_3s de vuelta al dossier.

Los frames del hook (0,0 / 0,8 / 1,6 / 3,0 s) no son decoracion: el texto en
pantalla de los primeros segundos suele contradecir a la voz, y esa tension es el
hook. Ver references/analisis.md §2.
"""
from __future__ import annotations

import argparse, glob, json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

MODELO = os.path.expanduser(
    os.environ.get("WHISPER_MODEL", "~/.cache/whisper-models/ggml-large-v3-turbo.bin"))
HOOK_TS = [0.0, 0.8, 1.6, 3.0]
MAX_ESCENAS = 12
UMBRAL_ESCENA = 0.3
ANCHO = 360
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def sh(args, timeout=1800):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def duracion(video: str) -> float | None:
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "csv=p=0", video], timeout=60)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


# --------------------------------------------------------------- conseguir el video

def asegurar_video(item: dict, media: str) -> str | None:
    m = item.setdefault("media", {})
    if m.get("video") and os.path.exists(m["video"]):
        return m["video"]

    destino = os.path.join(media, f"{item['id']}.mp4")
    if os.path.exists(destino) and os.path.getsize(destino) > 20_000:
        m["video"] = destino
        return destino

    if m.get("video_url_cdn"):
        r = sh(["curl", "-sL", "--max-time", "180", "-A", UA, "-o", destino,
                m["video_url_cdn"]], timeout=200)
        if r.returncode == 0 and os.path.exists(destino) and os.path.getsize(destino) > 20_000:
            m["video"] = destino
            return destino
        if os.path.exists(destino):
            os.remove(destino)

    url = item.get("url") or ""
    if any(x in url for x in ("youtube.com", "youtu.be", "instagram.com")):
        # sin extension en la plantilla + merge a mp4: yt-dlp pega el contenedor real
        # detras de lo que le des, y "algo.mp4" acaba llamandose "algo.mp4.webm"
        sh(["yt-dlp", "-f", "bv*[height<=720]+ba/b[height<=720]/b",
            "--merge-output-format", "mp4", "--no-warnings", "--no-playlist",
            "-o", destino[:-4] + ".%(ext)s", url], timeout=600)
        for cand in sorted(glob.glob(destino[:-4] + ".*")):
            if os.path.getsize(cand) > 20_000 and not cand.endswith((".json", ".part")):
                m["video"] = cand
                return cand
    return None


# ------------------------------------------------------------------------ frames

def frames(video: str, item: dict, media: str) -> None:
    m = item.setdefault("media", {})
    base = os.path.join(media, item["id"])
    dur = duracion(video) or 0
    item.setdefault("duracion_s", None)
    if dur and not item.get("duracion_s"):
        item["duracion_s"] = round(dur, 1)

    hook = []
    for i, t in enumerate(HOOK_TS):
        if dur and t > dur:
            break
        salida = f"{base}_h{i}.jpg"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", video,
            "-frames:v", "1", "-vf", f"scale={ANCHO}:-2", "-q:v", "4", salida], timeout=120)
        if os.path.exists(salida):
            hook.append(salida)
    m["frames_hook"] = hook
    m.setdefault("thumb", None)
    if hook:
        thumb = f"{base}_thumb.jpg"
        shutil.copyfile(hook[min(1, len(hook) - 1)], thumb)
        m["thumb"] = thumb

    patron = f"{base}_e%02d.jpg"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", video,
        "-vf", f"select='gt(scene,{UMBRAL_ESCENA})',scale={ANCHO}:-2",
        "-vsync", "vfr", "-frames:v", str(MAX_ESCENAS), "-q:v", "4", patron], timeout=600)
    escenas = sorted(f"{base}_e{i:02d}.jpg" for i in range(1, MAX_ESCENAS + 1)
                     if os.path.exists(f"{base}_e{i:02d}.jpg"))
    m["frames_escena"] = escenas
    item["cortes_por_min"] = round(len(escenas) / (dur / 60), 1) if dur and escenas else None


# ------------------------------------------------------------------ transcripcion

def transcribir(video: str, item: dict, media: str, idioma="auto") -> None:
    if item.get("transcripcion", {}) and (item.get("transcripcion") or {}).get("texto"):
        return
    if not os.path.exists(MODELO):
        print(f"    ! sin modelo de whisper en {MODELO}", file=sys.stderr)
        return

    base = os.path.join(media, item["id"])
    wav = f"{base}.wav"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vn",
        "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav], timeout=300)
    if not os.path.exists(wav):
        return

    sh(["whisper-cli", "-m", MODELO, "-f", wav, "-l", idioma, "-oj",
        "-of", base, "-np", "-t", "8"], timeout=1800)
    os.remove(wav)

    ruta = f"{base}.json"
    if not os.path.exists(ruta):
        return
    with open(ruta, encoding="utf-8") as f:
        crudo = json.load(f)

    segs = [{"t0": round(s["offsets"]["from"] / 1000, 2),
             "t1": round(s["offsets"]["to"] / 1000, 2),
             "txt": (s.get("text") or "").strip()}
            for s in crudo.get("transcription", []) if (s.get("text") or "").strip()]

    item["transcripcion"] = {
        "idioma": (crudo.get("result") or {}).get("language"),
        "texto": " ".join(s["txt"] for s in segs),
        "segmentos": segs,
    }
    tres = " ".join(s["txt"] for s in segs if s["t0"] < 3.2).strip()
    item.setdefault("hook", None)
    item["hook"] = {**(item.get("hook") or {}), "texto_3s": tres or None,
                    "texto_pantalla": None, "tipo": None}


# -------------------------------------------------------------------------- main

def elegir(d: dict, top: int, n_ads: int) -> list[dict]:
    piezas = [p for p in d.get("piezas", [])
              if p.get("tipo") in ("reel", "short", "video")]
    piezas.sort(key=lambda p: p.get("rango") or 99999)
    anuncios = sorted(
        [a for a in d.get("anuncios", []) if a.get("tipo_media") == "video"],
        key=lambda a: (not a.get("ganador"), -(a.get("dias_activo") or 0)))
    return piezas[:top] + anuncios[:n_ads]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dossier", default="dossier.json")
    ap.add_argument("--media", default="media")
    ap.add_argument("--top", type=int, default=20, help="piezas organicas por ranking")
    ap.add_argument("--ads", type=int, default=12, help="anuncios, ganadores primero")
    ap.add_argument("--idioma", default="auto")
    ap.add_argument("--solo-frames", action="store_true")
    a = ap.parse_args()

    d = c.cargar(a.dossier)
    os.makedirs(a.media, exist_ok=True)
    cola = elegir(d, a.top, a.ads)
    if not cola:
        print("  ! nada que procesar: cosecha primero")
        return 1

    print(f"  · {len(cola)} videos en cola (de uno en uno, ~20-40 s cada uno)")
    ok = fallos = 0
    for i, item in enumerate(cola, 1):
        etiqueta = (item.get("titulo") or item.get("caption")
                    or item.get("copy_primario") or item["id"])[:46].replace("\n", " ")
        video = asegurar_video(item, a.media)
        if not video:
            print(f"  [{i}/{len(cola)}] ✗ {item['id']} sin video accesible — {etiqueta}")
            item.setdefault("notas", None)
            item["notas"] = "video no accesible (URL del CDN caducada o descarga bloqueada)"
            fallos += 1
            continue
        frames(video, item, a.media)
        if not a.solo_frames:
            transcribir(video, item, a.media, a.idioma)
        t = ((item.get("transcripcion") or {}).get("texto") or "")
        print(f"  [{i}/{len(cola)}] ✓ {item['id']}  {len(item['media'].get('frames_escena') or [])} escenas"
              f"  {len(t)} car.  — {etiqueta}")
        ok += 1
        c.guardar(d, a.dossier)   # guardar en cada vuelta: una caida no tira el trabajo hecho

    c.fuente(d, "medios/transcripciones", "whisper-cli large-v3-turbo + ffmpeg",
             ok, 0.0, "alta", f"{fallos} sin video accesible" if fallos else None)
    c.guardar(d, a.dossier)
    print(f"  ✓ {ok} procesados, {fallos} sin video → {a.dossier}")
    print("  → Ahora LEE las transcripciones y MIRA los frames del hook. "
          "El patron esta en la repeticion literal y un resumen lo borra.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
