# PATCH_NOTES_GL02

## Added
1) Prometheus metrics
- API `/metrics` via prometheus-fastapi-instrumentator
- Worker `/metrics` via prometheus_client

2) OpenTelemetry tracing (OTLP)
- Enabled when `OTEL_EXPORTER_OTLP_ENDPOINT` is set.

3) Web security headers
- CSP + baseline security headers in `apps/web/next.config.mjs`

4) Rate limiting (SlowAPI)
- `POST /api/internal/observations` protected with `INTERNAL_INGEST_RATE_LIMIT`
- Redis option via `RATE_LIMIT_REDIS_URL`

5) AI Agents (vLLM-ready)
- `/api/ai/agents/*` endpoints, fall back to rules if LLM not configured.

6) OpenAPI contract lint (Spectral)
- `.spectral.yaml` + `tools/contracts` + CI step

## Modified files (high level)
- services/api/app/main.py
- services/api/app/routers/api.py
- services/api/app/routers/agents.py (new)
- services/api/app/observability.py (new)
- services/api/app/rate_limit.py (new)
- services/api/app/services/llm_client.py
- services/api/app/services/agent_assistant.py
- services/api/requirements.txt
- services/worker/app/worker.py
- services/worker/requirements.txt
- apps/web/next.config.mjs
- observability/prometheus.yml
- docker-compose.yml
- .github/workflows/ci.yml
- tools/contracts/* (new)
- docs/SECURITY_HEADERS.md (new)
- docs/AI_AGENTS_VLLM.md (new)
