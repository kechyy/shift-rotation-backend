#!/usr/bin/env bash
set -euo pipefail

# Always run from repo root (Railway cwd should already be here).
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

PORT="${PORT:-8000}"
echo "shift-rotation-backend starting"
echo "  pwd=${ROOT}"
echo "  port=${PORT}"
PYTHON="$(command -v python3 || command -v python)"
echo "  python=${PYTHON}"

exec "${PYTHON}" -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
