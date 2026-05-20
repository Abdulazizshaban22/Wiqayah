from __future__ import annotations
import os
from typing import Optional
import httpx

def llm_available() -> bool:
    return bool(os.getenv("LLM_BASE_URL"))

async def chat(prompt: str, system: str = "You are a helpful assistant.", model: Optional[str]=None) -> str:
    base = os.getenv("LLM_BASE_URL")
    key = (os.getenv("LLM_API_KEY") or "").strip()
    mdl = model or os.getenv("LLM_MODEL","gpt-4o-mini")
    if not base:
        raise RuntimeError("LLM not configured")
    url = base.rstrip("/") + "/v1/chat/completions"
    headers = {"Content-Type":"application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    payload = {
        "model": mdl,
        "messages": [{"role":"system","content":system},{"role":"user","content":prompt}],
        "temperature": 0.2
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, headers=headers, json=payload)
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]
