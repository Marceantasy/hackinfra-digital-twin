#!/usr/bin/env bash
# Levanta la demo completa desde cero: venv + dependencias + API (motor en vivo) + frontend.
#
# Uso:  scripts/demo.sh [--mock] [--api-port 8000] [--app-port 5173] [--no-app]
#   --mock      usa data/mock/ en vez de la red real de data/
#   --recorte   usa data/demo/: recorte de Irarrázaval con un semáforo por cruce (decisión 0016)
#   --no-app    solo la API (útil mientras el frontend no está en main)
# Variables:   PYTHON (default python3), VENV (default .venv)
#
# Ctrl+C cierra la API y el frontend.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

API_PORT=8000
APP_PORT=5173
MOCK=0
RUN_APP=1
while [ $# -gt 0 ]; do
  case "$1" in
    --mock) MOCK=1 ;;
    --recorte) MOCK=2 ;;
    --no-app) RUN_APP=0 ;;
    --api-port) API_PORT="$2"; shift ;;
    --app-port) APP_PORT="$2"; shift ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "Opción desconocida: $1" >&2; exit 2 ;;
  esac
  shift
done

PYTHON="${PYTHON:-python3}"
VENV="${VENV:-.venv}"
say() { printf '\033[1;36m▶ %s\033[0m\n' "$*"; }
die() { printf '\033[1;31m✖ %s\033[0m\n' "$*" >&2; exit 1; }

command -v "$PYTHON" >/dev/null || die "No encuentro $PYTHON (instala Python 3.11+)"

# 1. Entorno Python
if [ ! -x "$VENV/bin/python" ]; then
  say "Creando entorno virtual en $VENV"
  "$PYTHON" -m venv "$VENV"
fi
STAMP="$VENV/.requirements.sha"
REQ_SHA="$(sha1sum requirements.txt | cut -d' ' -f1)"
if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$REQ_SHA" ]; then
  say "Instalando dependencias de Python"
  "$VENV/bin/pip" install -q --upgrade pip
  "$VENV/bin/pip" install -q -r requirements.txt
  echo "$REQ_SHA" > "$STAMP"
fi

# 2. Datos
if [ "$MOCK" = 1 ]; then
  export DATA_DIR="$ROOT/data/mock"
elif [ "$MOCK" = 2 ]; then
  [ -f data/demo/network.geojson ] || die "No existe data/demo/ (python data/build_demo.py)"
  export DATA_DIR="$ROOT/data/demo"
elif [ -f data/network.geojson ]; then
  export DATA_DIR="$ROOT/data"
else
  say "No existe data/network.geojson: uso los mocks"
  export DATA_DIR="$ROOT/data/mock"
fi
[ -f .env ] || say "Aviso: no hay .env (no hace falta para la demo; ver .env.example)"

PIDS=()
cleanup() {
  trap - INT TERM EXIT
  if [ ${#PIDS[@]} -gt 0 ]; then
    say "Cerrando demo"
    for p in "${PIDS[@]}"; do pkill -TERM -P "$p" 2>/dev/null || true; kill "$p" 2>/dev/null || true; done
    sleep 0.5
    pkill -TERM -f "vite.*--port $APP_PORT" 2>/dev/null || true  # npm → node (vite) puede quedar huérfano
    wait 2>/dev/null || true
  fi
}
trap cleanup INT TERM EXIT

# 3. API
say "Levantando la API en http://localhost:$API_PORT (datos: ${DATA_DIR#"$ROOT"/})"
"$VENV/bin/uvicorn" api.main:app --host 0.0.0.0 --port "$API_PORT" --log-level warning &
PIDS+=($!)
for _ in $(seq 1 60); do
  if curl -fsS "http://localhost:$API_PORT/health" >/dev/null 2>&1; then break; fi
  kill -0 "${PIDS[0]}" 2>/dev/null || die "La API terminó al arrancar (revisa el error de arriba)"
  sleep 0.5
done
curl -fsS "http://localhost:$API_PORT/health" >/dev/null || die "La API no respondió en 30 s"

# 4. Frontend
if [ "$RUN_APP" = 1 ] && [ -f app/package.json ]; then
  command -v npm >/dev/null || die "No encuentro npm (instala Node 20+) o usa --no-app"
  if [ ! -d app/node_modules ]; then
    say "Instalando dependencias del frontend"
    (cd app && { [ -f package-lock.json ] && npm ci --silent || npm install --silent; })
  fi
  say "Levantando el frontend en http://localhost:$APP_PORT"
  (cd app && VITE_API_URL="http://localhost:$API_PORT" VITE_WS_URL="ws://localhost:$API_PORT/sim/stream" \
     npm run dev -- --port "$APP_PORT" --strictPort) &
  PIDS+=($!)
elif [ "$RUN_APP" = 1 ]; then
  say "app/package.json no existe todavía: solo se levanta la API"
fi

cat <<EOF

  ✅ Demo corriendo
     API:       http://localhost:$API_PORT   (estado: /sim/state · docs: /docs)
     Stream:    ws://localhost:$API_PORT/sim/stream
$( [ "$RUN_APP" = 1 ] && [ -f app/package.json ] && echo "     Frontend:  http://localhost:$APP_PORT" )
     Ctrl+C para cerrar.

EOF
wait
