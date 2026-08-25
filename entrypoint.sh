#!/usr/bin/env sh
set -eu

mkdir -p /app/data
echo "DATABASE_URL=${DATABASE_URL:-sqlite:////app/data/shift_rotation.db}"

exec python run.py
