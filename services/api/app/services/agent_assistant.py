from __future__ import annotations
from typing import Dict, Any, List, Optional
import os, json
import requests

def _rule_brief(case: Dict[str, Any], alerts: List[Dict[str, Any]], assets: Dict[str, Any]) -> Dict[str, Any]:
    top_alerts = sorted(alerts, key=lambda a: float(a.get("risk_score",0.0)), reverse=True)[:5]
    actions = []
    for a in top_alerts:
        actions.append({
            "ar": f"فتح إجراء فحص ميداني للأصل {assets.get(a.get('asset_id'), {}).get('name_ar','')} بسبب خطر={float(a.get('risk_score',0.0)):.2f}",
            "en": f"Open a field inspection for asset {assets.get(a.get('asset_id'), {}).get('name_en','')} due to risk={float(a.get('risk_score',0.0)):.2f}",
        })
    return {
        "summary": {
            "ar": f"ملخص الحالة: {case.get('status','')} | عدد التنبيهات المرتبطة: {len(alerts)}",
            "en": f"Case summary: {case.get('status','')} | linked alerts: {len(alerts)}",
        },
        "top_alerts": top_alerts,
        "recommended_actions": actions[:5],
        "mode": "rules"
    }

def _call_llm(messages: List[Dict[str,str]]) -> Optional[str]:
    base = os.getenv("LLM_BASE_URL","").strip()
    key = os.getenv("LLM_API_KEY","").strip()
    model = os.getenv("LLM_MODEL","gpt-4o-mini").strip()
    if not base:
        return None
    # OpenAI-compatible
    try:
        r = requests.post(
            f"{base.rstrip('/')}/v1/chat/completions",
            headers=({**({"Authorization": f"Bearer {key}"} if key else {}), "Content-Type":"application/json"}),
            json={"model": model, "messages": messages, "temperature": 0.2}
        )
        if r.status_code >= 300:
            return None
        j = r.json()
        return j["choices"][0]["message"]["content"]
    except Exception:
        return None

def build_case_brief(case: Dict[str, Any], alerts: List[Dict[str, Any]], assets: Dict[str, Any]) -> Dict[str, Any]:
    system = """You are a gov-grade heritage conservation assistant.
Return bilingual Arabic+English, structured JSON with:
- summary {ar,en}
- key_drivers (bullets)
- recommended_actions (bullets)
- confidence (0..1)
Be factual. If unsure, state assumptions."""

    prompt = {
      "case": case,
      "alerts": sorted(alerts, key=lambda a: float(a.get("risk_score",0.0)), reverse=True)[:10],
      "assets": {k: {"name_ar": v.get("name_ar"), "name_en": v.get("name_en"), "material": v.get("material")} for k,v in assets.items()}
    }

    content = _call_llm([
        {"role":"system","content":system},
        {"role":"user","content": json.dumps(prompt, ensure_ascii=False)}
    ])
    if not content:
        return _rule_brief(case, alerts, assets)

    # Best effort parse JSON, else wrap
    try:
        parsed = json.loads(content)
        parsed["mode"] = "llm"
        return parsed
    except Exception:
        return {"mode":"llm_text", "text": content}
