from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from ..db import get_session
from ..models import Alert, Asset, Case
from ..security import require_role
from ..services.agent_assistant import build_case_brief
from ..services.llm_client import llm_available, chat

router = APIRouter(tags=["ai-agents"])

def _safe_json(s: str) -> Any:
    try:
        return json.loads(s)
    except Exception:
        return {"text": s}

async def _agent(system: str, payload: Dict[str, Any], model: str | None = None) -> Any:
    content = await chat(prompt=json.dumps(payload, ensure_ascii=False), system=system, model=model)
    return _safe_json(content)

@router.get("/ai/agents/health")
def agents_health():
    return {"ok": True, "llm_available": llm_available()}

@router.get("/ai/agents/cases/{case_id}/brief-v2")
async def agents_case_brief_v2(request: Request, case_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)

    c = session.get(Case, case_id)
    if not c:
        raise HTTPException(404, "case not found")

    alerts: List[Alert] = []
    if c.source_alert_id:
        al = session.get(Alert, c.source_alert_id)
        if al:
            alerts = [al]

    asset_ids = list({a.asset_id for a in alerts})
    assets: Dict[str, Dict[str, Any]] = {}
    for aid in asset_ids:
        a = session.get(Asset, aid)
        if a:
            assets[aid] = {"id": a.id, "name_ar": a.name_ar, "name_en": a.name_en, "material": a.material, "zone_id": a.zone_id}

    case_dict = {"id": c.id, "status": c.status, "title_ar": c.title_ar, "title_en": c.title_en, "created_at": c.created_at.isoformat()}
    alerts_dict = [{"id": a.id, "asset_id": a.asset_id, "severity": a.severity, "status": a.status, "risk_score": float(a.risk_score), "created_at": a.created_at.isoformat()} for a in alerts]

    if not llm_available():
        base = build_case_brief(case_dict, alerts_dict, assets)
        return {"mode": "rules", "base": base}

    payload = {"case": case_dict, "alerts": alerts_dict, "assets": assets}

    triage = await _agent(
        system=(
            "You are a risk triage agent for heritage conservation. "
            "Return JSON with: summary{ar,en}, key_drivers[], urgency{level,reason}, confidence(0..1)."
        ),
        payload=payload,
    )

    compliance = await _agent(
        system=(
            "You are a PDPL and governance compliance agent. "
            "Return JSON with: pdpl_flags[], evidence_gaps[], recommended_controls[], confidence(0..1). "
            "Be conservative."
        ),
        payload={"case": case_dict, "alerts": alerts_dict, "assets": assets, "triage": triage},
    )

    executive = await _agent(
        system=(
            "You are an executive brief writer. "
            "Using the triage and compliance outputs, return bilingual JSON with: "
            "summary{ar,en}, recommended_actions[], decision_options[], confidence(0..1)."
        ),
        payload={"case": case_dict, "alerts": alerts_dict, "assets": assets, "triage": triage, "compliance": compliance},
    )

    return {
        "mode": "agents",
        "agents": {"triage": triage, "compliance": compliance, "executive": executive},
        "ts": datetime.utcnow().isoformat() + "Z",
    }
