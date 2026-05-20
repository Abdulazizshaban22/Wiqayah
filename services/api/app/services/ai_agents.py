from __future__ import annotations
import json
from typing import Dict, Any
from .llm_client import llm_available, chat

def _fallback(stats: Dict[str, Any]) -> Dict[str, str]:
    c = stats.get("counts", {})
    champ = stats.get("champion_model", {})
    ar = (
        "ملخص وطني (تلقائي)\n"
        f"- الأصول: {c.get('assets')} | المناطق: {c.get('zones')}\n"
        f"- التنبيهات النشطة: {c.get('active_alerts')} | القضايا المفتوحة: {c.get('open_cases')}\n"
        f"- زيارات ميدانية (7 أيام): {c.get('field_visits_7d')}\n"
        f"- تقارير Monitoring: {c.get('monitoring_reports')}\n"
        f"- Champion model: {champ.get('model') or 'N/A'} (metric: {champ.get('metric')})"
    )
    en = (
        "National summary (auto)\n"
        f"- Assets: {c.get('assets')} | Zones: {c.get('zones')}\n"
        f"- Active alerts: {c.get('active_alerts')} | Open cases: {c.get('open_cases')}\n"
        f"- Field visits (7d): {c.get('field_visits_7d')}\n"
        f"- Monitoring reports: {c.get('monitoring_reports')}\n"
        f"- Champion model: {champ.get('model') or 'N/A'} (metric: {champ.get('metric')})"
    )
    return {"ar": ar, "en": en}

async def national_summary(stats: Dict[str, Any]) -> Dict[str, Any]:
    if not llm_available():
        return _fallback(stats)
    prompt = (
        "Produce Gov-grade bilingual executive summary.\n"
        "Return JSON with keys: ar, en, actions_ar (top 5 actions with owners).\n"
        "Keep it conservative and evidence-based.\n\n"
        "STATS_JSON:\n" + json.dumps(stats, ensure_ascii=False)
    )
    out = await chat(prompt, system="You write crisp executive briefs.")
    try:
        return json.loads(out)
    except:
        return _fallback(stats)
