# Wiqayah OS — GO LIVE READY Pack

This bundle is patched to be production-safe:
- Decision OS + Evidence Packs routers are enabled
- Keycloak realm roles are aligned with API RBAC
- DB DDL removed from app startup (production uses Alembic migrations)
- API container runs `alembic upgrade head` automatically when `DB_SCHEMA_MODE=migrate`
- Web token storage for `wiqayah_token` moved from `localStorage` to `sessionStorage` (reduced XSS blast-radius)

## 1) Quick local run (dev)
```bash
docker compose up --build
```
- API: http://localhost:8000/health
- Swagger: http://localhost:8000/docs
- Keycloak: http://localhost:8080/auth
- Web: http://localhost:3000

In docker-compose, `DB_SCHEMA_MODE=create` is set for local convenience.

## 2) Production run (recommended)
Set:
- `DB_SCHEMA_MODE=migrate`
- `ENABLE_DEV_SEED=false` (default)

The API container will run:
```bash
alembic upgrade head
```
before starting Uvicorn.

## 3) RBAC
The realm now includes these roles:
- viewer, contractor, field, architect, planner, heritage, reviewer, ops, admin

Assign `planner` to users who need Matrix/Decisions/Evidence access.

## 4) Sanity checks
- `/health` returns `{ "ok": true }`
- `POST /api/matrix/build` appears in `/docs`
- `POST /api/evidence/packs/generate` appears in `/docs`
- Worker can post to `/api/internal/observations` using `INTERNAL_SHARED_SECRET`

## 5) Secrets / env (minimum)
- `INTERNAL_SHARED_SECRET` (rotate; do not use default)
- OIDC issuer/discovery/JWKS URLs must match Keycloak deployment
- Postgres credentials + host/port


---

# GL02 Additions (Observability + Security + Contracts)

## Metrics (Prometheus)
- API exposes `/metrics` (toggle via `METRICS_ENABLED=true|false`).
- Worker exposes metrics on `WORKER_METRICS_PORT` (default `9100`).

Local docker-compose now includes a `prometheus` service at:
- http://localhost:9090

## Tracing (OpenTelemetry)
If you set `OTEL_EXPORTER_OTLP_ENDPOINT`, the API will emit traces (OTLP gRPC).
Example:
- `OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317`
- `OTEL_SERVICE_NAME=wiqayah-api`

## Rate limiting (internal ingest)
`POST /api/internal/observations` is rate-limited via SlowAPI:
- `INTERNAL_INGEST_RATE_LIMIT` (default `120/second`)
For multi-instance production, provide Redis:
- `RATE_LIMIT_REDIS_URL=redis://...`

## Web security headers
`apps/web/next.config.mjs` sets CSP + baseline security headers.
See: `docs/SECURITY_HEADERS.md`

## AI Agents (vLLM-ready)
New endpoints:
- `GET /api/ai/agents/health`
- `GET /api/ai/agents/cases/{case_id}/brief-v2`
Configure `LLM_BASE_URL` + `LLM_MODEL` to use any OpenAI-compatible server (e.g., vLLM).

## Contract lint (Spectral)
Run:
- `cd tools/contracts && npm install && npm run lint`
CI runs Spectral to lint the OpenAPI spec under `docs/specs/`.
