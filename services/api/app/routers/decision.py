
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select
from pydantic import BaseModel, Field
from datetime import datetime
import json, uuid

from ..db import get_session
from ..security import require_role
from ..models import DecisionMatrix, Decision, DecisionTrace
from ..services.decision_matrix import score_matrix

router = APIRouter()

def _uuid() -> str:
    return str(uuid.uuid4())

class MatrixBuildRequest(BaseModel):
    site_id: str | None = None
    title: str = ""
    sectors: list[dict] = Field(default_factory=list)
    criteria: list[dict] = Field(default_factory=list)
    options: list[dict] = Field(default_factory=list)

class DecisionCreateRequest(BaseModel):
    matrix_id: str | None = None
    site_id: str | None = None
    selected_option_id: str
    rationale: str = ""

class TraceAppendRequest(BaseModel):
    event_type: str
    payload: dict = Field(default_factory=dict)

@router.post("/matrix/build")
def matrix_build(req: MatrixBuildRequest, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)
    results = score_matrix(req.sectors, req.criteria, req.options)
    m = DecisionMatrix(
        site_id=req.site_id,
        title=req.title,
        sectors_json=json.dumps(req.sectors, ensure_ascii=False),
        criteria_json=json.dumps(req.criteria, ensure_ascii=False),
        options_json=json.dumps(req.options, ensure_ascii=False),
        results_json=json.dumps(results, ensure_ascii=False),
        created_by=u.sub,
        created_at=datetime.utcnow(),
    )
    session.add(m)
    session.commit()
    session.refresh(m)

    session.add(DecisionTrace(ref_type="matrix", ref_id=m.id, event_type="create", actor=u.username,
                              payload_json=json.dumps({"title": req.title}, ensure_ascii=False)))
    session.add(DecisionTrace(ref_type="matrix", ref_id=m.id, event_type="score", actor="system",
                              payload_json=json.dumps({"results": results}, ensure_ascii=False)))
    session.commit()
    return {"matrix_id": m.id, "status": m.status, "results": results}

@router.get("/matrix/{matrix_id}")
def matrix_get(matrix_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    m = session.get(DecisionMatrix, matrix_id)
    if not m:
        raise HTTPException(404, "Matrix not found")
    return {
        "id": m.id,
        "site_id": m.site_id,
        "title": m.title,
        "status": m.status,
        "sectors": json.loads(m.sectors_json or "[]"),
        "criteria": json.loads(m.criteria_json or "[]"),
        "options": json.loads(m.options_json or "[]"),
        "results": json.loads(m.results_json or "{}"),
        "created_by": m.created_by,
        "created_at": m.created_at.isoformat() + "Z",
    }

@router.post("/matrix/{matrix_id}/trace")
def matrix_trace_append(matrix_id: str, req: TraceAppendRequest, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)
    m = session.get(DecisionMatrix, matrix_id)
    if not m:
        raise HTTPException(404, "Matrix not found")
    t = DecisionTrace(ref_type="matrix", ref_id=matrix_id, event_type=req.event_type, actor=u.username,
                      payload_json=json.dumps(req.payload, ensure_ascii=False))
    session.add(t)
    session.commit()
    return {"ok": True, "trace_id": t.id}

@router.get("/matrix/{matrix_id}/trace")
def matrix_trace_list(matrix_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(DecisionTrace).where(DecisionTrace.ref_type=="matrix").where(DecisionTrace.ref_id==matrix_id).order_by(DecisionTrace.created_at.asc())
    rows = session.exec(q).all()
    return {"trace":[{"id":r.id, "event_type":r.event_type, "actor":r.actor, "payload":json.loads(r.payload_json or "{}"), "created_at": r.created_at.isoformat()+"Z"} for r in rows]}

@router.post("/matrix/{matrix_id}/submit")
def matrix_submit(matrix_id: str, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)
    m = session.get(DecisionMatrix, matrix_id)
    if not m:
        raise HTTPException(404, "Matrix not found")
    m.status = "submitted"
    session.add(m)
    session.add(DecisionTrace(ref_type="matrix", ref_id=matrix_id, event_type="submit", actor=u.username,
                              payload_json=json.dumps({}, ensure_ascii=False)))
    session.commit()
    return {"ok": True, "status": m.status}

@router.post("/matrix/{matrix_id}/approve")
def matrix_approve(matrix_id: str, request: Request, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    m = session.get(DecisionMatrix, matrix_id)
    if not m:
        raise HTTPException(404, "Matrix not found")
    m.status = "approved"
    session.add(m)
    session.add(DecisionTrace(ref_type="matrix", ref_id=matrix_id, event_type="approve", actor=u.username,
                              payload_json=json.dumps({}, ensure_ascii=False)))
    session.commit()
    return {"ok": True, "status": m.status}

# Decisions
@router.post("/decisions")
def decision_create(req: DecisionCreateRequest, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)
    d = Decision(matrix_id=req.matrix_id, site_id=req.site_id, selected_option_id=req.selected_option_id,
                 rationale=req.rationale, created_by=u.sub, created_at=datetime.utcnow())
    session.add(d)
    session.commit()
    session.refresh(d)
    session.add(DecisionTrace(ref_type="decision", ref_id=d.id, event_type="create", actor=u.username,
                              payload_json=json.dumps({"matrix_id": req.matrix_id, "selected_option_id": req.selected_option_id}, ensure_ascii=False)))
    session.commit()
    return {"decision_id": d.id, "status": d.status}

@router.get("/decisions/{decision_id}")
def decision_get(decision_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    d = session.get(Decision, decision_id)
    if not d:
        raise HTTPException(404, "Decision not found")
    return {
        "id": d.id,
        "matrix_id": d.matrix_id,
        "site_id": d.site_id,
        "selected_option_id": d.selected_option_id,
        "rationale": d.rationale,
        "status": d.status,
        "created_by": d.created_by,
        "created_at": d.created_at.isoformat() + "Z",
    }

@router.post("/decisions/{decision_id}/trace")
def decision_trace_append(decision_id: str, req: TraceAppendRequest, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)
    d = session.get(Decision, decision_id)
    if not d:
        raise HTTPException(404, "Decision not found")
    t = DecisionTrace(ref_type="decision", ref_id=decision_id, event_type=req.event_type, actor=u.username,
                      payload_json=json.dumps(req.payload, ensure_ascii=False))
    session.add(t)
    session.commit()
    return {"ok": True, "trace_id": t.id}

@router.get("/decisions/{decision_id}/trace")
def decision_trace_list(decision_id: str, request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(DecisionTrace).where(DecisionTrace.ref_type=="decision").where(DecisionTrace.ref_id==decision_id).order_by(DecisionTrace.created_at.asc())
    rows = session.exec(q).all()
    return {"trace":[{"id":r.id, "event_type":r.event_type, "actor":r.actor, "payload":json.loads(r.payload_json or "{}"), "created_at": r.created_at.isoformat()+"Z"} for r in rows]}

@router.post("/decisions/{decision_id}/submit")
def decision_submit(decision_id: str, request: Request, session: Session = Depends(get_session)):
    u = require_role("planner")(request, session)
    d = session.get(Decision, decision_id)
    if not d:
        raise HTTPException(404, "Decision not found")
    d.status = "submitted"
    session.add(d)
    session.add(DecisionTrace(ref_type="decision", ref_id=decision_id, event_type="submit", actor=u.username, payload_json="{}"))
    session.commit()
    return {"ok": True, "status": d.status}

@router.post("/decisions/{decision_id}/approve")
def decision_approve(decision_id: str, request: Request, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    d = session.get(Decision, decision_id)
    if not d:
        raise HTTPException(404, "Decision not found")
    d.status = "approved"
    session.add(d)
    session.add(DecisionTrace(ref_type="decision", ref_id=decision_id, event_type="approve", actor=u.username, payload_json="{}"))
    session.commit()
    return {"ok": True, "status": d.status}
