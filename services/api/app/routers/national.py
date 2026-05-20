from __future__ import annotations
from fastapi import APIRouter, Depends, Request
from sqlmodel import Session, select
from ..db import get_session
from ..security import require_role
from ..services.national_stats import compute_stats
from ..services.ai_agents import national_summary
from ..models import MonitoringReport
import json

router = APIRouter()

@router.get("/national/stats")
def stats(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    return compute_stats(session)

@router.get("/national/monitoring/reports")
def list_reports(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    rows = session.exec(select(MonitoringReport).order_by(MonitoringReport.created_at.desc()).limit(200)).all()
    return {"reports":[
        {"id": r.id, "type": r.report_type, "site": r.site_name, "code": r.site_code,
         "status": r.status, "start": r.period_start, "end": r.period_end,
         "created_at": r.created_at.isoformat()+"Z"}
        for r in rows
    ]}

@router.post("/national/monitoring/reports")
def create_report(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role("admin")(request, session)
    r = MonitoringReport(
        report_type=payload.get("report_type","periodic"),
        site_name=payload.get("site_name",""),
        site_code=payload.get("site_code",""),
        period_start=payload.get("period_start",""),
        period_end=payload.get("period_end",""),
        status="draft",
        content_json=json.dumps(payload.get("content",{}), ensure_ascii=False),
    )
    session.add(r); session.commit(); session.refresh(r)
    return {"id": r.id}

@router.get("/national/monitoring/reports/{rid}")
def get_report(request: Request, rid: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    r = session.get(MonitoringReport, rid)
    if not r:
        return {"error":"not_found"}
    return {
        "id": r.id, "type": r.report_type, "site": r.site_name, "code": r.site_code,
        "status": r.status, "start": r.period_start, "end": r.period_end,
        "content": json.loads(r.content_json or "{}"),
        "created_at": r.created_at.isoformat()+"Z"
    }

@router.get("/national/monitoring/reports/{rid}/export")
def export_report(request: Request, rid: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    r = session.get(MonitoringReport, rid)
    if not r:
        return {"error":"not_found"}
    return {
        "type": r.report_type,
        "site_name": r.site_name,
        "site_code": r.site_code,
        "period_start": r.period_start,
        "period_end": r.period_end,
        "status": r.status,
        "content": json.loads(r.content_json or "{}"),
        "created_at": r.created_at.isoformat()+"Z"
    }

@router.get("/ai/summary")
async def ai_summary(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    s = compute_stats(session)
    return await national_summary(s)
