#!/usr/bin/env sh
set -eu

MODE="${DB_SCHEMA_MODE:-migrate}"

if [ "$MODE" = "migrate" ] || [ "$MODE" = "auto" ] || [ "$MODE" = "prod" ]; then
  echo "[startup] Running Alembic migrations..."
  alembic -c /app/alembic.ini upgrade head
else
  echo "[startup] DB_SCHEMA_MODE=$MODE (skipping Alembic)."
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
