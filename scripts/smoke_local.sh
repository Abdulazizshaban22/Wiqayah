#!/usr/bin/env bash
set -euo pipefail

API_BASE=${API_BASE:-http://localhost:8000}

echo "[1/3] Checking API health..."
curl -fsS "$API_BASE/health" | cat

echo "\n[2/3] Checking OpenAPI..."
curl -fsS "$API_BASE/openapi.json" >/dev/null

echo "\n[3/3] Done. (For protected endpoints, login via Web -> Keycloak first.)"
