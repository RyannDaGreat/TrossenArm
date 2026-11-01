#!/usr/bin/env bash
# Command: build the viewer and run its single hardware-owning Python backend.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export UV_CACHE_DIR="$ROOT/agents/.scratchpad/uv-cache"
export UV_PYTHON_INSTALL_DIR="$ROOT/agents/.scratchpad/uv-python"
PORT="${TROSSEN_WEB_PORT:-28347}"
HOST="${TROSSEN_WEB_HOST:-127.0.0.1}"
TLS_ARGS=()
SCHEME=http
if [[ -n "${TROSSEN_WEB_SSL_CERTFILE:-}" || -n "${TROSSEN_WEB_SSL_KEYFILE:-}" ]]; then
    : "${TROSSEN_WEB_SSL_CERTFILE:?Both TLS certificate and key are required}"
    : "${TROSSEN_WEB_SSL_KEYFILE:?Both TLS certificate and key are required}"
    TLS_ARGS=(--ssl-certfile "$TROSSEN_WEB_SSL_CERTFILE" --ssl-keyfile "$TROSSEN_WEB_SSL_KEYFILE")
    SCHEME=https
fi
printf 'Building the Svelte viewer; stop all other camera/robot owners before starting.\n'
npm ci --prefix web/source/frontend --no-audit --no-fund
npm run build --prefix web/source/frontend
printf 'Opening hardware once. Viewer: %s://%s:%s\n' "$SCHEME" "$HOST" "$PORT"
exec uv run --extra robot --locked uvicorn server:app --app-dir web/source/backend --host "$HOST" --port "$PORT" --ws-per-message-deflate false "${TLS_ARGS[@]}"
