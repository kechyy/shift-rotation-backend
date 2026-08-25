#!/usr/bin/env bash
set -euo pipefail

# Always run from repo root (Railway cwd should already be here).
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"

echo "shift-rotation-backend starting"
echo "  pwd=${ROOT}"
PYTHON="$(command -v python3 || command -v python)"
echo "  python=${PYTHON}"

exec "${PYTHON}" run.py
