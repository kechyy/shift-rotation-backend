#!/usr/bin/env sh
set -eu

mkdir -p /app/data

PORT="${PORT:-8000}"
echo "Starting uvicorn on 0.0.0.0:${PORT}"
echo "DATABASE_URL=${DATABASE_URL:-sqlite:////app/data/shift_rotation.db}"

exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
