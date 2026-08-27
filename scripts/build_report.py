#!/usr/bin/env python3
"""dossier.json → informe.html autocontenido, blanco y negro.

  python3 build_report.py dossier.json --out informe.html
  python3 build_report.py dossier.json --out informe.html --ligero   (enlaza, no incrusta)

Un solo archivo, sin red y sin dependencias: las imagenes se reescalan y se incrustan
en base64, los datos van embebidos y el HTML se dibuja en cliente. Se abre con doble
clic dentro de tres meses y sigue funcionando.

Para retocar el diseño, edita assets/report_template.html y vuelve a lanzar esto:
iterar el look no cuesta ni una llamada de red.
"""
from __future__ import annotations

import argparse, base64, io, json, os, sys, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTILLA = os.path.join(RAIZ, "assets", "report_template.html")

ANCHO_FRAME = 320
ANCHO_CAPTURA = 560
ALTO_MAX_CAPTURA = 1500   # las capturas de pagina completa son larguisimas; manda el pliegue
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

try:
    from PIL import Image
except ImportError:
    Image = None


def _leer(ruta_o_url: str) -> bytes | None:
    if ruta_o_url.startswith("http"):
        try:
            req = urllib.request.Request(ruta_o_url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=12) as r:
                return r.read()
        except Exception:
            return None
    return open(ruta_o_url, "rb").read() if os.path.exists(ruta_o_url) else None


def incrustar(ruta: str | None, ancho: int, alto_max: int | None = None,
              cache: dict | None = None) -> str | None:
    """Devuelve un data: URI. Si no se puede, devuelve la ruta original tal cual."""
    if not ruta or ruta.startswith("data:"):
        return ruta
    if cache is not None and ruta in cache:
        return cache[ruta]

    crudo = _leer(ruta)
    if crudo is None:
        return ruta

    if Image is not None:
        try:
            im = Image.open(io.BytesIO(crudo))
            im = im.convert("RGB")
            if alto_max and im.height > alto_max * (im.width / ancho):
                im = im.crop((0, 0, im.width, int(alto_max * (im.width / ancho))))
            if im.width > ancho:
                im = im.resize((ancho, max(1, round(im.height * ancho / im.width))),
                               Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=72, optimize=True, progressive=True)
            crudo = buf.getvalue()
        except Exception:
            pass

    uri = "data:image/jpeg;base64," + base64.b64encode(crudo).decode()
    if cache is not None:
        cache[ruta] = uri
    return uri


def aligerar(d: dict) -> dict:
    """Fuera lo que el informe no dibuja. El dossier lo conserva todo igualmente."""
    for col in ("piezas", "anuncios"):
        for x in d.get(col, []):
            m = x.get("media") or {}
            m.pop("video_url_cdn", None)
            m.pop("slides", None)
            x.pop("comentarios_muestra", None)
            t = x.get("transcripcion")
            if isinstance(t, dict):
                t.pop("segmentos", None)
    for n in (d.get("embudo") or {}).get("nodos", []):
        n.pop("texto", None)
        n.pop("clicables", None)
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dossier", nargs="?", default="dossier.json")
    ap.add_argument("--out", default="informe.html")
    ap.add_argument("--ligero", action="store_true",
                    help="enlaza las imagenes en vez de incrustarlas (informe pequeño, no portatil)")
    ap.add_argument("--plantilla", default=PLANTILLA)
    a = ap.parse_args()

    with open(a.dossier, encoding="utf-8") as f:
        d = json.load(f)
    base = os.path.dirname(os.path.abspath(a.dossier))
    salida_dir = os.path.dirname(os.path.abspath(a.out)) or "."

    def resolver(p):
        if not p or p.startswith(("http", "data:")):
            return p
        return p if os.path.isabs(p) else os.path.join(base, p)

    if not a.ligero:
        cache: dict = {}
        for col in ("piezas", "anuncios"):
            for x in d.get(col, []):
                m = x.get("media") or {}
                m["thumb"] = incrustar(resolver(m.get("thumb")), ANCHO_FRAME, cache=cache)
                for k in ("frames_hook", "frames_escena"):
                    m[k] = [incrustar(resolver(f), ANCHO_FRAME, cache=cache)
                            for f in (m.get(k) or [])]
        for n in (d.get("embudo") or {}).get("nodos", []):
            n["captura"] = incrustar(resolver(n.get("captura")), ANCHO_CAPTURA,
                                     ALTO_MAX_CAPTURA, cache)
        for p in d.get("perfiles", []):
            p["avatar_img"] = incrustar(resolver(p.get("avatar_img")), 160, cache=cache)
    else:
        rel = lambda p: (p if not p or p.startswith(("http", "data:"))
                         else os.path.relpath(resolver(p), salida_dir))
        for col in ("piezas", "anuncios"):
            for x in d.get(col, []):
                m = x.get("media") or {}
                m["thumb"] = rel(m.get("thumb"))
                for k in ("frames_hook", "frames_escena"):
                    m[k] = [rel(f) for f in (m.get(k) or [])]
        for n in (d.get("embudo") or {}).get("nodos", []):
            n["captura"] = rel(n.get("captura"))

    d = aligerar(d)
    nombre = (d.get("competidor", {}).get("nombre")
              or next((p.get("nombre") or p.get("handle") for p in d.get("perfiles", [])), None)
              or "Competidor")

    with open(a.plantilla, encoding="utf-8") as f:
        html = f.read()
    # </script> dentro del JSON cerraria la etiqueta antes de tiempo
    crudo = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("__TITULO__", f"Radiografía · {nombre}").replace("__DOSSIER__", crudo)

    os.makedirs(salida_dir, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(html)

    mb = os.path.getsize(a.out) / 1e6
    print(f"  ✓ {os.path.abspath(a.out)}  ({mb:.1f} MB, "
          f"{len(d.get('piezas', []))} piezas · {len(d.get('anuncios', []))} anuncios · "
          f"{len((d.get('embudo') or {}).get('nodos', []))} nodos)")
    if mb > 18:
        print("  ! pesa mucho para enviarlo por correo — repite con --ligero")
    if Image is None and not a.ligero:
        print("  · sin Pillow: las imagenes van sin reescalar (pip3 install pillow)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
