#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] Starting stack..."
docker compose up -d --build

echo "[2/4] Waiting for API health..."
for i in {1..60}; do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
    echo "API is healthy."
    break
  fi
  sleep 2
  if [[ $i -eq 60 ]]; then
    echo "API did not become healthy" >&2
    docker compose logs --tail=200 api || true
    exit 1
  fi
done

echo "[3/4] Keycloak ready check..."
for i in {1..60}; do
  if curl -fsS http://localhost:8080/auth/health/ready >/dev/null 2>&1; then
    echo "Keycloak is ready."
    break
  fi
  sleep 2
  if [[ $i -eq 60 ]]; then
    echo "Keycloak did not become ready" >&2
    docker compose logs --tail=200 keycloak || true
    exit 1
  fi
done

echo "[4/4] Done. Open http://localhost:3000"
