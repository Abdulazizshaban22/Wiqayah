from __future__ import annotations
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Request
from sqlmodel import Session, select
from ..db import get_session
from ..security import require_role
from ..models import WorkOrder, Material, InventoryItem, WorkOrderMaterial, JobPlan, SLACalendar, EscalationRule, ContractorProfile, ContractorScorecard
import json

router = APIRouter()

@router.get("/ops/workorders")
def list_workorders(request: Request, status: str|None=None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(WorkOrder).order_by(WorkOrder.created_at.desc())
    if status:
        q = q.where(WorkOrder.status==status)
    rows = session.exec(q.limit(500)).all()
    return {"workorders":[
        {
            "id": w.id,
            "asset_id": w.asset_id,
            "title": w.title,
            "priority": w.priority,
            "status": w.status,
            "sla_hours": w.sla_hours,
            "due_at": w.due_at.isoformat()+"Z" if w.due_at else None,
            "contractor_name": w.contractor_name,
            "cost_code": w.cost_code,
            "estimated_cost": w.estimated_cost,
            "actual_cost": w.actual_cost,
            "created_at": w.created_at.isoformat()+"Z",
            "updated_at": w.updated_at.isoformat()+"Z",
        } for w in rows
    ]}

@router.post("/ops/workorders")
def create_workorder(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role("admin")(request, session)
    sla = int(payload.get("sla_hours", 72))
    due = payload.get("due_at")
    due_dt = None
    if due:
        try:
            due_dt = datetime.fromisoformat(due.replace("Z",""))
        except:
            due_dt = None
    if not due_dt:
        due_dt = datetime.utcnow() + timedelta(hours=sla)

    w = WorkOrder(
        asset_id=payload.get("asset_id",""),
        title=payload.get("title",""),
        description=payload.get("description",""),
        priority=payload.get("priority","medium"),
        status=payload.get("status","open"),
        sla_hours=sla,
        due_at=due_dt,
        contractor_name=payload.get("contractor_name",""),
        cost_code=payload.get("cost_code",""),
        estimated_cost=float(payload.get("estimated_cost", 0.0)),
        actual_cost=float(payload.get("actual_cost", 0.0)),
        updated_at=datetime.utcnow()
    )
    session.add(w); session.commit(); session.refresh(w)
    return {"id": w.id}

@router.patch("/ops/workorders/{wid}")
def update_workorder(request: Request, wid: str, payload: dict, session: Session = Depends(get_session)):
    require_role("admin")(request, session)
    w = session.get(WorkOrder, wid)
    if not w:
        return {"error":"not_found"}
    for k in ["title","description","priority","status","contractor_name","cost_code"]:
        if k in payload:
            setattr(w, k, payload[k])
    for k in ["estimated_cost","actual_cost"]:
        if k in payload:
            setattr(w, k, float(payload[k] or 0.0))
    if "sla_hours" in payload:
        w.sla_hours = int(payload["sla_hours"])
    if "due_at" in payload:
        try:
            w.due_at = datetime.fromisoformat(str(payload["due_at"]).replace("Z",""))
        except:
            pass
    w.updated_at = datetime.utcnow()
    session.add(w); session.commit(); session.refresh(w)
    return {"ok": True}


# ---- Materials & Inventory ----
@router.get("/ops/materials")
def list_materials(request: Request, q: str|None=None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    stmt = select(Material).order_by(Material.created_at.desc())
    if q:
        stmt = stmt.where((Material.sku.contains(q)) | (Material.name_ar.contains(q)) | (Material.name_en.contains(q)))
    rows = session.exec(stmt.limit(500)).all()
    return {"materials":[{"id":m.id,"sku":m.sku,"name_ar":m.name_ar,"name_en":m.name_en,"unit":m.unit,"unit_cost":m.unit_cost} for m in rows]}

@router.post("/ops/materials")
def create_material(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role("admin")(request, session)
    m = Material(sku=payload.get('sku',''), name_ar=payload.get('name_ar',''), name_en=payload.get('name_en',''), unit=payload.get('unit','unit'), unit_cost=float(payload.get('unit_cost',0.0)), meta_json=json.dumps(payload.get('meta',{}) or {}, ensure_ascii=False))
    session.add(m); session.commit(); session.refresh(m)
    return {"id": m.id}

@router.get("/ops/inventory")
def list_inventory(request: Request, location: str|None=None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    stmt = select(InventoryItem).order_by(InventoryItem.updated_at.desc())
    if location:
        stmt = stmt.where(InventoryItem.location==location)
    rows = session.exec(stmt.limit(500)).all()
    return {"inventory":[{"id":i.id,"location":i.location,"material_id":i.material_id,"qty_on_hand":i.qty_on_hand,"reorder_point":i.reorder_point,"reorder_qty":i.reorder_qty,"updated_at":i.updated_at.isoformat()+'Z'} for i in rows]}

@router.post("/ops/inventory")
def upsert_inventory(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role("admin")(request, session)
    location = payload.get('location','main')
    material_id = payload.get('material_id','')
    stmt = select(InventoryItem).where(InventoryItem.location==location, InventoryItem.material_id==material_id)
    row = session.exec(stmt).first()
    if not row:
        row = InventoryItem(location=location, material_id=material_id)
    for k in ['qty_on_hand','reorder_point','reorder_qty']:
        if k in payload:
            setattr(row, k, float(payload.get(k,0.0) or 0.0))
    row.updated_at = datetime.utcnow()
    session.add(row); session.commit(); session.refresh(row)
    return {"id": row.id}

# ---- Job plans, SLA calendars, escalation rules ----
@router.get('/ops/jobplans')
def list_jobplans(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(JobPlan).order_by(JobPlan.created_at.desc()).limit(300)).all()
    return {"jobplans":[{"id":j.id,"code":j.code,"title_ar":j.title_ar,"title_en":j.title_en,"default_sla_hours":j.default_sla_hours} for j in rows]}

@router.post('/ops/jobplans')
def create_jobplan(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    j = JobPlan(code=payload.get('code',''), title_ar=payload.get('title_ar',''), title_en=payload.get('title_en',''), steps_json=json.dumps(payload.get('steps',[]) or [], ensure_ascii=False), default_sla_hours=int(payload.get('default_sla_hours',72)), default_materials_json=json.dumps(payload.get('default_materials',[]) or [], ensure_ascii=False))
    session.add(j); session.commit(); session.refresh(j)
    return {"id": j.id}

@router.get('/ops/sla/calendars')
def list_sla_calendars(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(SLACalendar).order_by(SLACalendar.created_at.desc()).limit(100)).all()
    return {"calendars":[{"id":c.id,"name":c.name,"tz":c.tz,"workdays":json.loads(c.workdays_json or '{}'),"hours":json.loads(c.hours_json or '{}'),"holidays":json.loads(c.holidays_json or '[]')} for c in rows]}

@router.post('/ops/sla/calendars')
def create_sla_calendar(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    c = SLACalendar(name=payload.get('name','Default'), tz=payload.get('tz','Asia/Riyadh'), workdays_json=json.dumps(payload.get('workdays',{}) or {}, ensure_ascii=False), hours_json=json.dumps(payload.get('hours',{}) or {}, ensure_ascii=False), holidays_json=json.dumps(payload.get('holidays',[]) or [], ensure_ascii=False))
    session.add(c); session.commit(); session.refresh(c)
    return {"id": c.id}

@router.get('/ops/escalations')
def list_escalations(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(EscalationRule).order_by(EscalationRule.created_at.desc()).limit(200)).all()
    return {"rules":[{"id":r.id,"name":r.name,"applies_to_priority":r.applies_to_priority,"trigger_pct":r.trigger_pct,"action":json.loads(r.action_json or '{}')} for r in rows]}

@router.post('/ops/escalations')
def create_escalation(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    r = EscalationRule(name=payload.get('name',''), applies_to_priority=payload.get('applies_to_priority','*'), trigger_pct=float(payload.get('trigger_pct',0.8)), action_json=json.dumps(payload.get('action',{}) or {}, ensure_ascii=False))
    session.add(r); session.commit(); session.refresh(r)
    return {"id": r.id}

# ---- Contractor portal & scorecards ----
@router.get('/ops/contractors')
def list_contractors(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(ContractorProfile).order_by(ContractorProfile.created_at.desc()).limit(300)).all()
    return {"contractors":[{"id":c.id,"name":c.name,"portal_enabled":c.portal_enabled,"contact":json.loads(c.contact_json or '{}'),"kpis":json.loads(c.kpis_json or '{}')} for c in rows]}

@router.post('/ops/contractors')
def create_contractor(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    c = ContractorProfile(name=payload.get('name',''), portal_enabled=bool(payload.get('portal_enabled', True)), contact_json=json.dumps(payload.get('contact',{}) or {}, ensure_ascii=False), kpis_json=json.dumps(payload.get('kpis',{}) or {}, ensure_ascii=False))
    session.add(c); session.commit(); session.refresh(c)
    return {"id": c.id}

@router.get('/ops/contractors/{cid}/scorecards')
def get_scorecards(request: Request, cid: str, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    rows = session.exec(select(ContractorScorecard).where(ContractorScorecard.contractor_id==cid).order_by(ContractorScorecard.created_at.desc()).limit(24)).all()
    return {"scorecards":[{"id":s.id,"period":s.period,"rating":s.rating,"metrics":json.loads(s.metrics_json or '{}')} for s in rows]}

@router.post('/ops/contractors/{cid}/scorecards')
def upsert_scorecard(request: Request, cid: str, payload: dict, session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    period = payload.get('period','')
    stmt = select(ContractorScorecard).where(ContractorScorecard.contractor_id==cid, ContractorScorecard.period==period)
    s = session.exec(stmt).first()
    if not s:
        s = ContractorScorecard(contractor_id=cid, period=period)
    s.metrics_json = json.dumps(payload.get('metrics',{}) or {}, ensure_ascii=False)
    s.rating = float(payload.get('rating',0.0))
    s.created_at = datetime.utcnow()
    session.add(s); session.commit(); session.refresh(s)
    return {"id": s.id}

# ---- Ops KPIs ----
@router.get('/ops/kpis')
def ops_kpis(request: Request, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    # basic KPIs derived from WorkOrders and Inventory
    w_all = session.exec(select(WorkOrder)).all()
    open_count = sum(1 for w in w_all if w.status in ('open','assigned','in_progress'))
    done_count = sum(1 for w in w_all if w.status in ('done','closed'))
    avg_cost = (sum((w.actual_cost or 0.0) for w in w_all) / max(1, len(w_all)))
    inv = session.exec(select(InventoryItem)).all()
    low_stock = sum(1 for i in inv if (i.qty_on_hand or 0.0) <= (i.reorder_point or 0.0))
    return {"kpis":{
        "workorders_total": len(w_all),
        "workorders_open": open_count,
        "workorders_done": done_count,
        "avg_actual_cost": round(avg_cost, 2),
        "inventory_items": len(inv),
        "inventory_low_stock": low_stock,
    }}
