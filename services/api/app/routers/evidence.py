
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlmodel import Session, select
from pydantic import BaseModel, Field
from datetime import datetime
import json, os, uuid

from ..db import get_session
from ..security import require_role
from ..settings import settings
from ..models import EvidencePack, MonitoringReport, HeritageImpactAssessment, DisasterDrill, DrillRun, DecisionMatrix, Decision, DecisionTrace, Case, WorkOrder
from ..services.evidence_packs import build_unified_evidence, persist_evidence

router = APIRouter()

def _uuid() -> str:
    return str(uuid.uuid4())

class EvidenceGenerateRequest(BaseModel):
    kind: str = Field(description="report|decision|intervention")
    ref_type: str = Field(description="report|hia|drill|matrix|decision|case|workorder|asset|site")
    ref_id: str
    title: str = ""
    meta: dict = Field(default_factory=dict)

def _load_trace(session: Session, ref_type: str, ref_id: str) -> list[dict]:
    q = select(DecisionTrace).where(DecisionTrace.ref_type==ref_type).where(DecisionTrace.ref_id==ref_id).order_by(DecisionTrace.created_at.asc())
    rows = session.exec(q).all()
    return [{"id":r.id,"event_type":r.event_type,"actor":r.actor,"payload":json.loads(r.payload_json or "{}"),"created_at":r.created_at.isoformat()+"Z"} for r in rows]

@router.post("/evidence/packs/generate")
def generate_pack(req: EvidenceGenerateRequest, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)

    payload: dict = {"ref": {"type": req.ref_type, "id": req.ref_id}, "meta": req.meta, "generated_by": u.username}

    title = req.title or f"Wiqayah Evidence Pack — {req.kind}"

    # Pull canonical payload from DB
    if req.ref_type == "report":
        r = session.get(MonitoringReport, req.ref_id)
        if not r: raise HTTPException(404, "Report not found")
        payload["report"] = {"id": r.id, "type": r.report_type, "site_code": r.site_code, "site_name": r.site_name, "period_start": r.period_start, "period_end": r.period_end, "status": r.status, "content": json.loads(r.content_json or "{}")}
    elif req.ref_type == "hia":
        h = session.get(HeritageImpactAssessment, req.ref_id)
        if not h: raise HTTPException(404, "HIA not found")
        payload["hia"] = {"id": h.id, "site_code": h.site_code, "site_name": h.site_name, "status": h.status, "content": json.loads(h.content_json or "{}")}
    elif req.ref_type == "drill":
        d = session.get(DisasterDrill, req.ref_id)
        if not d: raise HTTPException(404, "Drill not found")
        payload["drill"] = {
            "id": d.id,
            "site_code": d.site_code,
            "name": d.name,
            "scenario": d.scenario,
            "playbook": json.loads(d.playbook_json or "{}"),
            "schedule": json.loads(d.schedule_json or "{}"),
            "created_at": d.created_at.isoformat() + "Z",
        }
        # attach last run (optional)
        q = select(DrillRun).where(DrillRun.drill_id==d.id).order_by(DrillRun.started_at.desc())
        run = session.exec(q).first()
        if run:
            payload["drill_run"] = {
                "id": run.id,
                "started_at": run.started_at.isoformat() + "Z",
                "ended_at": run.ended_at.isoformat() + "Z" if run.ended_at else None,
                "outcomes": json.loads(run.outcomes_json or "{}"),
                "lessons": json.loads(run.lessons_json or "[]"),
            }

    elif req.ref_type == "matrix":
        m = session.get(DecisionMatrix, req.ref_id)
        if not m: raise HTTPException(404, "Matrix not found")
        payload["matrix"] = {"id": m.id, "site_id": m.site_id, "title": m.title, "status": m.status,
                             "sectors": json.loads(m.sectors_json or "[]"),
                             "criteria": json.loads(m.criteria_json or "[]"),
                             "options": json.loads(m.options_json or "[]"),
                             "results": json.loads(m.results_json or "{}")}
        payload["trace"] = _load_trace(session, "matrix", m.id)
    elif req.ref_type == "decision":
        dec = session.get(Decision, req.ref_id)
        if not dec: raise HTTPException(404, "Decision not found")
        payload["decision"] = {"id": dec.id, "matrix_id": dec.matrix_id, "site_id": dec.site_id, "selected_option_id": dec.selected_option_id,
                               "rationale": dec.rationale, "status": dec.status, "created_at": dec.created_at.isoformat()+"Z"}
        payload["trace"] = _load_trace(session, "decision", dec.id)
        if dec.matrix_id:
            m = session.get(DecisionMatrix, dec.matrix_id)
            if m:
                payload["matrix"] = {"id": m.id, "title": m.title, "results": json.loads(m.results_json or "{}")}
    elif req.ref_type == "case":
        c = session.get(Case, req.ref_id)
        if not c: raise HTTPException(404, "Case not found")
        payload["case"] = {
            "id": c.id,
            "asset_id": c.asset_id,
            "status": c.status,
            "severity": c.severity,
            "title_ar": c.title_ar,
            "title_en": c.title_en,
            "summary_ar": c.summary_ar,
            "summary_en": c.summary_en,
            "meta": json.loads(c.meta_json or "{}"),
            "created_at": c.created_at.isoformat() + "Z",
        }

    elif req.ref_type == "workorder":
        w = session.get(WorkOrder, req.ref_id)
        if not w: raise HTTPException(404, "WorkOrder not found")
        payload["workorder"] = {
            "id": w.id,
            "asset_id": w.asset_id,
            "title": w.title,
            "description": w.description,
            "status": w.status,
            "priority": w.priority,
            "sla_hours": w.sla_hours,
            "due_at": w.due_at.isoformat() + "Z" if w.due_at else None,
            "contractor": w.contractor_name,
            "estimated_cost": float(w.estimated_cost),
            "actual_cost": float(w.actual_cost),
            "meta": json.loads(w.meta_json or "{}"),
            "created_at": w.created_at.isoformat() + "Z",
            "updated_at": w.updated_at.isoformat() + "Z",
        }

    else:
        # allow external ref types but won't enrich
        pass

    evidence, pdf_bytes, sha = build_unified_evidence(req.kind, title, payload)
    pack_id = _uuid()
    json_path, pdf_path = persist_evidence(settings.STORAGE_DIR, pack_id, evidence, pdf_bytes)

    pack = EvidencePack(
        id=pack_id,
        kind=req.kind,
        ref_type=req.ref_type,
        ref_id=req.ref_id,
        sha256=sha,
        json_path=json_path,
        pdf_path=pdf_path,
        meta_json=json.dumps(req.meta, ensure_ascii=False),
        created_at=datetime.utcnow(),
    )
    session.add(pack)
    session.commit()
    return {"pack_id": pack.id, "sha256": pack.sha256, "json_path": pack.json_path, "pdf_path": pack.pdf_path}

@router.get("/evidence/packs/{pack_id}")
def pack_meta(pack_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    p = session.get(EvidencePack, pack_id)
    if not p: raise HTTPException(404, "Pack not found")
    return {"id": p.id, "kind": p.kind, "ref_type": p.ref_type, "ref_id": p.ref_id, "sha256": p.sha256, "created_at": p.created_at.isoformat()+"Z", "meta": json.loads(p.meta_json or "{}")}

@router.get("/evidence/packs/{pack_id}.json")
def pack_json(pack_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    p = session.get(EvidencePack, pack_id)
    if not p: raise HTTPException(404, "Pack not found")
    if not p.json_path or not os.path.exists(p.json_path):
        raise HTTPException(404, "Evidence JSON not found on disk")
    return FileResponse(p.json_path, media_type="application/json", filename=f"{pack_id}.json")

@router.get("/evidence/packs/{pack_id}.pdf")
def pack_pdf(pack_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    p = session.get(EvidencePack, pack_id)
    if not p: raise HTTPException(404, "Pack not found")
    if not p.pdf_path or not os.path.exists(p.pdf_path):
        raise HTTPException(404, "Evidence PDF not found on disk")
    return FileResponse(p.pdf_path, media_type="application/pdf", filename=f"{pack_id}.pdf")
