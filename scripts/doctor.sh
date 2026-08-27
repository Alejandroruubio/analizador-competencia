#!/usr/bin/env bash
# Comprueba (y con --instalar deja listo) todo lo que /competidor necesita.
#
#   bash doctor.sh              → diagnostico, no toca nada
#   bash doctor.sh --instalar   → instala lo que falte
#
# Al final dice que rutas quedan disponibles, porque la skill funciona con lo que
# haya: sin Apify se cosecha con Playwright, sin Whisper se pierde la transcripcion
# pero el resto del informe sigue en pie.
set -uo pipefail

SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODELO_DIR="$HOME/.cache/whisper-models"
MODELO="$MODELO_DIR/ggml-large-v3-turbo.bin"
INSTALAR=0; [[ "${1:-}" == "--instalar" ]] && INSTALAR=1

V="\033[0m"; OK="\033[32m✓\033[0m"; NO="\033[31m✗\033[0m"; AV="\033[33m•\033[0m"; B="\033[1m"
falta=(); pendiente=()

linea () { printf "  %b %-22s %s\n" "$1" "$2" "${3:-}"; }

# ------------------------------------------------------------------ basicos
echo -e "\n${B}Entorno de /competidor${V}\n"

for par in "yt-dlp:yt-dlp:YouTube e Instagram" "ffmpeg:ffmpeg:frames y audio" \
           "ffprobe:ffmpeg:duracion" "node:node:rastreo del embudo" \
           "python3:python:cosechadores" "curl::descargas" "jq:jq:opcional"; do
  IFS=: read -r bin brew desc <<< "$par"
  if command -v "$bin" >/dev/null 2>&1; then
    linea "$OK" "$bin" "$desc"
  else
    linea "$NO" "$bin" "$desc"
    [[ -n "$brew" ]] && falta+=("brew install $brew")
  fi
done

# ------------------------------------------------------------------ whisper
if command -v whisper-cli >/dev/null 2>&1; then
  linea "$OK" "whisper-cli" "transcripcion local, gratis"
else
  linea "$NO" "whisper-cli" "transcripcion local"
  falta+=("brew install whisper-cpp")
fi

if [[ -f "$MODELO" ]]; then
  linea "$OK" "modelo whisper" "$(du -h "$MODELO" | cut -f1) large-v3-turbo"
else
  linea "$NO" "modelo whisper" "faltan ~1,6 GB"
  pendiente+=("modelo")
fi

# --------------------------------------------------------------- playwright
if [[ -d "$SKILL/node_modules/playwright" ]]; then
  PW=$(node -p "require('$SKILL/node_modules/playwright/package.json').version" 2>/dev/null || echo "?")
  linea "$OK" "playwright" "v$PW en la skill"
  if node -e "
      const {chromium}=require('$SKILL/node_modules/playwright');
      process.exit(require('fs').existsSync(chromium.executablePath())?0:1)" 2>/dev/null; then
    linea "$OK" "chromium" "navegador listo"
  else
    linea "$NO" "chromium" "sin binario"
    pendiente+=("chromium")
  fi
else
  linea "$NO" "playwright" "necesario para embudo y rutas gratis"
  pendiente+=("playwright")
fi

# ---------------------------------------------------------------- opcional
echo
ENV_FILE="$SKILL/.env"
[[ -f .env ]] && ENV_FILE=".env"
TOKEN=$(grep -E '^APIFY_TOKEN=' "$ENV_FILE" 2>/dev/null | cut -d= -f2- | tr -d '"' | tr -d "'")
if [[ -n "${APIFY_TOKEN:-}" || ( -n "$TOKEN" && "$TOKEN" != "tu_token_aqui" ) ]]; then
  linea "$OK" "APIFY_TOKEN" "ruta HTTP directa disponible"
  APIFY=http
elif [[ -f "$SKILL/.env" ]]; then
  linea "$AV" "APIFY_TOKEN" "sin token — se usara el MCP de Apify si esta, o Playwright"
  APIFY=mcp
else
  linea "$AV" ".env" "no existe (opcional) — copia .env.ejemplo si quieres usar Apify por HTTP"
  APIFY=mcp
fi

# ---------------------------------------------------------------- instalar
if (( ${#falta[@]} || ${#pendiente[@]} )); then
  echo
  if (( INSTALAR )); then
    echo -e "${B}Instalando…${V}"
    for cmd in "${falta[@]:-}"; do [[ -n "$cmd" ]] && { echo "  $ $cmd"; eval "$cmd"; }; done

    if [[ " ${pendiente[*]} " == *" playwright "* || " ${pendiente[*]} " == *" chromium "* ]]; then
      echo "  $ npm install playwright  (en la skill)"
      [[ -f "$SKILL/package.json" ]] || cat > "$SKILL/package.json" <<'PKG'
{ "name": "competidor-skill", "private": true, "type": "module",
  "dependencies": { "playwright": "^1.49.0" } }
PKG
      (cd "$SKILL" && npm install --silent --no-fund --no-audit \
        && npx --yes playwright install chromium)
    fi

    if [[ " ${pendiente[*]} " == *" modelo "* ]]; then
      echo "  $ descargando ggml-large-v3-turbo (~1,6 GB)"
      mkdir -p "$MODELO_DIR"
      curl -L --progress-bar -o "$MODELO" \
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin" \
        || { echo "  ! fallo la descarga; borra $MODELO y reintenta"; rm -f "$MODELO"; }
    fi
    echo -e "\n  Vuelve a lanzar ${B}bash doctor.sh${V} para confirmar.\n"
    exit 0
  else
    echo -e "${B}Falta algo. Arreglalo con:${V}\n"
    echo "    bash $SKILL/scripts/doctor.sh --instalar"
    echo -e "\n  O a mano:"
    for cmd in "${falta[@]:-}"; do [[ -n "$cmd" ]] && echo "    $cmd"; done
    [[ " ${pendiente[*]} " == *" playwright "* ]] && echo "    (cd $SKILL && npm install playwright && npx playwright install chromium)"
    [[ " ${pendiente[*]} " == *" chromium "* ]] && echo "    (cd $SKILL && npx playwright install chromium)"
    [[ " ${pendiente[*]} " == *" modelo "* ]] && echo "    mkdir -p $MODELO_DIR && curl -L -o $MODELO https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin"
  fi
fi

# ------------------------------------------------------------------- rutas
echo -e "\n${B}Rutas disponibles${V}\n"
tiene () { command -v "$1" >/dev/null 2>&1; }
PW_OK=0; [[ -d "$SKILL/node_modules/playwright" ]] && PW_OK=1

printf "  %-26s %s\n" "YouTube organico" \
  "$(tiene yt-dlp && echo 'yt-dlp — gratis, sin cuenta' || echo 'BLOQUEADO: falta yt-dlp')"
printf "  %-26s %s\n" "Instagram organico" \
  "$( [[ $APIFY == http ]] && echo 'Apify (HTTP) · Playwright con sesion' \
     || { (( PW_OK )) && echo 'MCP de Apify · Playwright con sesion' || echo 'solo MCP de Apify'; } )"
printf "  %-26s %s\n" "Meta Ads Library" \
  "$( (( PW_OK )) && echo 'Playwright — GRATIS, es la ruta por defecto' || echo 'solo Apify (instala Playwright para la ruta gratis)' )"
printf "  %-26s %s\n" "Embudo" \
  "$( (( PW_OK )) && echo 'Playwright' || echo 'BLOQUEADO: instala Playwright' )"
printf "  %-26s %s\n" "Transcripcion" \
  "$( tiene whisper-cli && [[ -f $MODELO ]] && echo 'whisper.cpp local — gratis e ilimitada' \
     || echo 'subtitulos automaticos de YouTube (IG se queda sin texto)' )"
printf "  %-26s %s\n" "Frames" \
  "$(tiene ffmpeg && echo 'ffmpeg' || echo 'BLOQUEADO: falta ffmpeg')"
echo
