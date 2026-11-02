#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export UV_CACHE_DIR=agents/.scratchpad/uv-cache
export UV_PYTHON_INSTALL_DIR=agents/.scratchpad/uv-python
exec uv run --locked uvicorn server:app --app-dir recording-viewer --host 0.0.0.0 --port "${RECORDING_VIEWER_PORT:-39461}"
