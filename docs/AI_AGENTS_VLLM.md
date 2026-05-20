# AI Agents + vLLM (GL02)

GL02 adds `/api/ai/agents/*` endpoints that can use any OpenAI-compatible chat server.

## Configure (works with vLLM)
Set environment variables on the API service:

- `LLM_BASE_URL`  (example: `http://vllm:8000`)
- `LLM_MODEL`     (example: `NousResearch/Meta-Llama-3-8B-Instruct`)
- `LLM_API_KEY`   (optional; if your server enforces auth, provide it)

## Endpoints
- `GET /api/ai/agents/health`
- `GET /api/ai/agents/cases/{case_id}/brief-v2`

If `LLM_BASE_URL` is missing, the API falls back to rules-only assistant outputs.

## Notes
- For strict production security, protect the vLLM server behind a private network + WAF and do not rely solely on API keys.
