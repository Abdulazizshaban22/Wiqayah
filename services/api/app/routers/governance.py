from __future__ import annotations
from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import Response
from sqlmodel import Session, select
from datetime import datetime
import json
from ..db import get_session
from ..security import require_role
from ..models import MonitoringReport, HeritageImpactAssessment, DisasterDrill, DrillRun
from ..services.reports import build_soc_pdf
from ..services.gov_reports import build_periodic_pdf, build_hia_pdf, build_drill_pdf

router = APIRouter()

@router.get('/gov/reports')
def list_reports(request: Request, report_type: str|None=None, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    q = select(MonitoringReport).order_by(MonitoringReport.created_at.desc())
    if report_type:
        q = q.where(MonitoringReport.report_type==report_type)
    rows = session.exec(q.limit(500)).all()
    return {"reports":[{
        "id": r.id,
        "report_type": r.report_type,
        "site_code": r.site_code,
        "site_name": r.site_name,
        "period_start": r.period_start,
        "period_end": r.period_end,
        "status": r.status,
        "created_at": r.created_at.isoformat()+"Z",
    } for r in rows]}

@router.post('/gov/reports')
def create_report(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    r = MonitoringReport(
        report_type=payload.get('report_type','periodic'),
        site_name=payload.get('site_name',''),
        site_code=payload.get('site_code',''),
        period_start=payload.get('period_start',''),
        period_end=payload.get('period_end',''),
        status=payload.get('status','draft'),
        content_json=json.dumps(payload.get('content', {}) or {}, ensure_ascii=False),
        created_at=datetime.utcnow(),
    )
    session.add(r); session.commit(); session.refresh(r)
    return {"id": r.id}

@router.get('/gov/reports/{rid}')
def get_report(request: Request, rid: str, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    r = session.get(MonitoringReport, rid)
    if not r:
        raise HTTPException(404, 'not found')
    return {
        "id": r.id,
        "report_type": r.report_type,
        "site_name": r.site_name,
        "site_code": r.site_code,
        "period_start": r.period_start,
        "period_end": r.period_end,
        "status": r.status,
        "content": json.loads(r.content_json or '{}')
    }

@router.post('/gov/reports/{rid}/status')
def set_report_status(request: Request, rid: str, payload: dict, session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    r = session.get(MonitoringReport, rid)
    if not r:
        raise HTTPException(404,'not found')
    r.status = payload.get('status', r.status)
    session.add(r); session.commit();
    return {"ok": True}

@router.get('/gov/reports/{rid}/pdf')
def report_pdf(request: Request, rid: str, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    r = session.get(MonitoringReport, rid)
    if not r:
        raise HTTPException(404,'not found')
    content = json.loads(r.content_json or '{}')
    title = f"Wiqayah {r.report_type.upper()} | {r.site_code or r.site_name}"
    if r.report_type == 'soc':
        pdf = build_soc_pdf(title, content.get('site', {}), content.get('monitoring', {}), content.get('risks', {}))
    elif r.report_type == 'periodic':
        pdf = build_periodic_pdf(title, content)
    else:
        # reactive or generic
        pdf = build_periodic_pdf(title, content)
    headers = {"Content-Type":"application/pdf", "Content-Disposition": f"inline; filename={rid}.pdf"}
    return Response(content=pdf, headers=headers)

# --- HIA ---
@router.get('/gov/hia')
def list_hia(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(HeritageImpactAssessment).order_by(HeritageImpactAssessment.created_at.desc()).limit(200)).all()
    return {"hia":[{"id":h.id,"site_code":h.site_code,"site_name":h.site_name,"project_name":h.project_name,"status":h.status,"created_at":h.created_at.isoformat()+"Z"} for h in rows]}

@router.post('/gov/hia')
def create_hia(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    h = HeritageImpactAssessment(
        site_code=payload.get('site_code',''),
        site_name=payload.get('site_name',''),
        project_name=payload.get('project_name',''),
        status=payload.get('status','draft'),
        content_json=json.dumps(payload.get('content', {}) or {}, ensure_ascii=False),
        created_at=datetime.utcnow(),
    )
    session.add(h); session.commit(); session.refresh(h)
    return {"id": h.id}

@router.get('/gov/hia/{hid}/pdf')
def hia_pdf(request: Request, hid: str, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    h = session.get(HeritageImpactAssessment, hid)
    if not h:
        raise HTTPException(404,'not found')
    content = json.loads(h.content_json or '{}')
    title = f"HIA | {h.site_code} | {h.project_name}"
    pdf = build_hia_pdf(title, h.__dict__, content)
    headers = {"Content-Type":"application/pdf", "Content-Disposition": f"inline; filename=hia-{hid}.pdf"}
    return Response(content=pdf, headers=headers)

# --- Disaster drills ---
@router.get('/gov/drills')
def list_drills(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(DisasterDrill).order_by(DisasterDrill.created_at.desc()).limit(200)).all()
    return {"drills":[{"id":d.id,"site_code":d.site_code,"name":d.name,"scenario":d.scenario,"created_at":d.created_at.isoformat()+"Z"} for d in rows]}

@router.post('/gov/drills')
def create_drill(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    d = DisasterDrill(
        site_code=payload.get('site_code',''),
        name=payload.get('name',''),
        scenario=payload.get('scenario',''),
        playbook_json=json.dumps(payload.get('playbook', {}) or {}, ensure_ascii=False),
        schedule_json=json.dumps(payload.get('schedule', {}) or {}, ensure_ascii=False),
        created_at=datetime.utcnow(),
    )
    session.add(d); session.commit(); session.refresh(d)
    return {"id": d.id}

@router.post('/gov/drills/{did}/run')
def start_drill_run(request: Request, did: str, payload: dict, session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    d = session.get(DisasterDrill, did)
    if not d:
        raise HTTPException(404,'not found')
    run = DrillRun(drill_id=did, outcomes_json=json.dumps(payload.get('outcomes', {}) or {}, ensure_ascii=False), lessons_json=json.dumps(payload.get('lessons', []) or [], ensure_ascii=False))
    session.add(run); session.commit(); session.refresh(run)
    return {"id": run.id}

@router.get('/gov/drills/{did}/pdf')
def drill_pdf(request: Request, did: str, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    d = session.get(DisasterDrill, did)
    if not d:
        raise HTTPException(404,'not found')
    playbook = json.loads(d.playbook_json or '{}')
    schedule = json.loads(d.schedule_json or '{}')
    title = f"Drill | {d.site_code} | {d.name}"
    pdf = build_drill_pdf(title, d.__dict__, playbook, schedule)
    headers = {"Content-Type":"application/pdf", "Content-Disposition": f"inline; filename=drill-{did}.pdf"}
    return Response(content=pdf, headers=headers)
