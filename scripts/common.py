"""Utilidades compartidas por los cosechadores de /competidor.

Todo aterriza en un unico dossier.json. Ver references/dossier.md.
"""
from __future__ import annotations

import json
import os
import re
import statistics
import unicodedata
from datetime import datetime, timezone, timedelta

VERSION = "1.0"

# tipos que compiten entre si en el ranking
TIPOS = ("reel", "carrusel", "imagen", "short", "video")

UMBRAL_OUTLIER = 2.5
UMBRAL_ANOMALO = 25   # por encima de esto ya no es rendimiento organico
VENTANA = 5          # 5 vecinas a cada lado
RECIENTE_H = 72      # por debajo de esto, el indice todavia no significa nada


# ---------------------------------------------------------------- utilidades

def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t or "competidor"


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def a_iso(valor) -> str | None:
    """Acepta ISO, epoch o AAAAMMDD (yt-dlp) y devuelve ISO UTC."""
    if valor in (None, "", 0):
        return None
    if isinstance(valor, (int, float)):
        return datetime.fromtimestamp(valor, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    s = str(valor).strip()
    if re.fullmatch(r"\d{8}", s):
        return f"{s[:4]}-{s[4:6]}-{s[6:]}T12:00:00Z"
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    except ValueError:
        return None


def _dt(iso: str | None):
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None


def limpio(n):
    """IG devuelve -1 cuando oculta un contador. -1 no es cero, es 'no lo se'."""
    if n is None:
        return None
    try:
        n = int(n)
    except (TypeError, ValueError):
        return None
    return None if n < 0 else n


# ------------------------------------------------------------------- dossier

def dossier_vacio(nombre="", profundidad="estandar", pais_ads="ES", idioma="es") -> dict:
    return {
        "meta": {"generado": ahora(), "version": VERSION, "profundidad": profundidad,
                 "pais_ads": pais_ads, "idioma": idioma},
        "competidor": {"nombre": nombre, "web": None, "resumen": None,
                       "handles": {"instagram": None, "youtube": None, "tiktok": None}},
        "perfiles": [], "piezas": [], "anuncios": [],
        "embudo": {"arquetipo": None, "nodos": [], "aristas": [], "sin_rastrear": []},
        "sintesis": {}, "fuentes": [],
    }


def cargar(path: str) -> dict:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return dossier_vacio()


def guardar(d: dict, path: str) -> None:
    d.setdefault("meta", {})["generado"] = ahora()
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def fundir(d: dict, clave: str, nuevos: list, id_key="id") -> int:
    """Inserta o actualiza por id. Re-cosechar no duplica ni pierde lo procesado."""
    idx = {x.get(id_key): i for i, x in enumerate(d.get(clave, []))}
    d.setdefault(clave, [])
    añadidos = 0
    for n in nuevos:
        k = n.get(id_key)
        if k in idx:
            d[clave][idx[k]].update({kk: vv for kk, vv in n.items() if vv is not None})
        else:
            d[clave].append(n)
            idx[k] = len(d[clave]) - 1
            añadidos += 1
    return añadidos


def fuente(d: dict, que: str, como: str, n: int, coste_usd=0.0,
           fiabilidad="alta", notas=None) -> None:
    d.setdefault("fuentes", []).append(
        {"que": que, "como": como, "cuando": ahora(), "n": n,
         "coste_usd": round(coste_usd, 4), "fiabilidad": fiabilidad, "notas": notas})


# ------------------------------------------------------- ranking normalizado

def calcular_indices(piezas: list[dict]) -> None:
    """indice = views / mediana de las vecinas en el tiempo, mismo formato y plataforma.

    Las views absolutas premian a lo viejo y a lo publicado cuando la cuenta ya era
    grande. El indice mide desviacion respecto al momento, que es lo unico comparable.
    Ver references/analisis.md §1.
    """
    grupos: dict[tuple, list] = {}
    for p in piezas:
        grupos.setdefault((p.get("plataforma"), p.get("tipo")), []).append(p)

    ahora_dt = datetime.now(timezone.utc)

    for (_, _), grupo in grupos.items():
        grupo.sort(key=lambda p: p.get("fecha") or "")
        vistas = [(_metrica(p), p) for p in grupo]
        validas = [v for v, _ in vistas if v is not None]
        global_med = statistics.median(validas) if validas else None

        for i, (v, p) in enumerate(vistas):
            f = _dt(p.get("fecha"))
            p["reciente"] = bool(f and ahora_dt - f < timedelta(hours=RECIENTE_H))

            if v is None:
                p["indice"] = None
                p["outlier"] = p["anomalo"] = False
                continue

            vecinas = [w for j, (w, _) in enumerate(vistas)
                       if j != i and abs(j - i) <= VENTANA and w is not None]
            base = statistics.median(vecinas) if len(vecinas) >= 4 else global_med
            p["indice"] = round(v / base, 2) if base else None
            # Un indice de tres cifras no es un hook que funciono: casi siempre es un
            # video que empujaron con publicidad, o una pieza vieja de otra epoca de la
            # cuenta. Se conserva el numero —mentir sobre el seria peor— pero se marca,
            # porque si encabeza el ranking sin aviso se lleva el informe por delante.
            p["anomalo"] = bool(p["indice"] and p["indice"] > UMBRAL_ANOMALO)
            p["outlier"] = bool(p["indice"] and p["indice"] >= UMBRAL_OUTLIER
                                and not p["reciente"] and not p["anomalo"])

    rankeadas = sorted((p for p in piezas if p.get("indice") is not None),
                       key=lambda p: -p["indice"])
    for r, p in enumerate(rankeadas, 1):
        p["rango"] = r
    for p in piezas:
        p.setdefault("rango", None)


def _metrica(p: dict):
    """Views si las hay; si no, interacciones. Nunca se mezclan dentro de un grupo."""
    m = p.get("metricas") or {}
    if m.get("views") is not None:
        return m["views"]
    partes = [m.get("likes"), m.get("comments")]
    return sum(x for x in partes if x is not None) if any(x is not None for x in partes) else None


def calcular_er(piezas: list[dict], seguidores: dict[str, int]) -> None:
    for p in piezas:
        m = p.get("metricas") or {}
        segs = seguidores.get(p.get("plataforma"))
        base = m.get("views") or segs
        inter = sum(x for x in (m.get("likes"), m.get("comments"), m.get("shares"),
                                m.get("saves")) if x)
        p["er"] = round(inter / base, 4) if base and inter else None


# --------------------------------------------------------- señales del texto

RE_DM = re.compile(
    r"(?:comenta|comentá|escribe|escribí|manda|mandá|env[ií]a(?:me)?|pon|escr[ií]beme|"
    r"comment|dm)\s+(?:la\s+palabra\s+|el\s+c[oó]digo\s+|the\s+word\s+)?"
    r"[«\"'“]?([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9]{2,19})[»\"'”]?",
    re.IGNORECASE)

RE_URL = re.compile(r"https?://[^\s<>\"')\]]+")

RE_HASHTAG = re.compile(r"#(\w+)", re.UNICODE)


def dm_keyword(texto: str | None) -> str | None:
    """En IG el embudo empieza a menudo en un DM, no en el link de la bio."""
    if not texto:
        return None
    for m in RE_DM.finditer(texto):
        palabra = m.group(1)
        if palabra.isupper() and palabra not in ("DM", "IG", "YT", "LINK", "BIO", "OK"):
            return palabra
    return None


def urls(texto: str | None) -> list[str]:
    return list(dict.fromkeys(RE_URL.findall(texto or "")))


def hashtags(texto: str | None) -> list[str]:
    return ["#" + h for h in RE_HASHTAG.findall(texto or "")]
