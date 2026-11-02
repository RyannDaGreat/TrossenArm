#!/usr/bin/env bash
# Command: add HTTPS to the running HTTP dashboard without opening hardware again.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
exec node web/source/https-proxy.mjs
