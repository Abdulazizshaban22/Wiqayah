from __future__ import annotations

import json
import os
import shutil
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlmodel import Session, select

from ..db import get_session
from ..governance_v10 import audit_event
from ..models import (
    Alert,
    Asset,
    CalibrationProfile,
    Case,
    CaseAttachment,
    EnvTimeseries,
    FieldVisit,
    HeritageSite,
    IoTDevice,
    ModelAlert,
    ModelRun,
    Notification,
    Observation,
    RiskForecast,
    SettingsKV,
    Task,
    Zone,
)
from ..security import require_internal, require_role
from ..rate_limit import limiter, INTERNAL_INGEST_RATE_LIMIT
from ..settings import settings
from ..services.agent_assistant import build_case_brief
from ..services.env_features import compute_static_env_vector
from ..services.env_refresh import refresh_zone_env
from ..services.fusion import fuse_multi, gaussian_fuse, confidence_from_var
from ..services.gis_exog import build_exog_for_asset, build_future_exog_for_asset
from ..services.model_monitor import merge_thresholds, should_alert, should_promote
from ..services.model_zoo import model_zoo_forecast
from ..services.predictor import clamp01, forecast_risk_from_components
from ..services.reports import build_evidence_pdf, build_soc_pdf
from ..services.risk_engine import compute_risk
from ..services.weather_exog import build_exog_series, build_future_exog

router = APIRouter()


def _uuid() -> str:
    return str(uuid.uuid4())


def _try_uuid(v: str | None) -> uuid.UUID | None:
    if not v:
        return None
    try:
        return uuid.UUID(str(v))
    except Exception:
        return None


def audit(
    session: Session,
    actor: str,
    action: str,
    entity: str = "",
    entity_id: str = "",
    meta: dict | None = None,
):
    """Unified audit logger.

    We store actor information inside meta. actor_id is only set if actor can be parsed as UUID.
    """

    meta_out = dict(meta or {})
    meta_out.setdefault("actor", actor)
    audit_event(
        session=session,
        tenant_id=settings.default_tenant_uuid,
        action=action,
        object_type=entity or "",
        object_id=_try_uuid(entity_id),
        actor_id=_try_uuid(actor),
        meta=meta_out,
    )


def storage_dir() -> str:
    d = os.getenv("STORAGE_DIR", settings.STORAGE_DIR)
    os.makedirs(d, exist_ok=True)
    return d


@router.get("/me")
def me(request: Request, session: Session = Depends(get_session)):
    p = require_role("viewer")(request, session)
    return {
        "sub": p.sub,
        "username": p.username,
        "email": p.email,
        "roles": sorted(list(p.roles)),
        "issuer": p.issuer,
    }


@router.post("/admin/dev/seed")
def dev_seed(request: Request, session: Session = Depends(get_session)):
    """Dev-only seed.

    Enabled only when ENABLE_DEV_SEED=true.
    """

    p = require_role("admin")(request, session)
    if os.getenv("ENABLE_DEV_SEED", "false").lower() != "true":
        raise HTTPException(status_code=404, detail="Not found")

    # Idempotent-ish: if zones exist, do nothing
    if session.exec(select(Zone)).first():
        return {"ok": True, "message": "already seeded"}

    z1 = Zone(
        name_ar="منطقة تجريبية",
        name_en="Demo Zone",
        region_code="TAIF",
        min_lat=21.20,
        min_lon=40.30,
        max_lat=21.60,
        max_lon=40.60,
    )
    session.add(z1)
    session.commit()
    session.refresh(z1)

    a1 = Asset(zone_id=z1.id, name_ar="بوابة قديمة", name_en="Old Gate", material="stone", lat=21.42, lon=40.45)
    a2 = Asset(zone_id=z1.id, name_ar="سور تراثي", name_en="Heritage Wall", material="adobe", lat=21.39, lon=40.47)
    session.add_all([a1, a2])
    session.commit()

    audit(session, p.username, "dev.seed", "zone", z1.id, {"assets": [a1.id, a2.id]})
    return {"ok": True, "zone_id": z1.id, "assets": [a1.id, a2.id]}

# ---- Zones & Assets ----
@router.get("/zones")
def list_zones(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    zones = session.exec(select(Zone).order_by(Zone.created_at.desc())).all()
    return zones

@router.post("/zones")
def create_zone(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("admin")(request, session)
    z = Zone(
        name_ar=payload.get("name_ar",""),
        name_en=payload.get("name_en",""),
        region_code=payload.get("region_code","KSA"),
        min_lat=float(payload.get("min_lat",0.0)),
        min_lon=float(payload.get("min_lon",0.0)),
        max_lat=float(payload.get("max_lat",0.0)),
        max_lon=float(payload.get("max_lon",0.0)),
    )
    session.add(z); session.commit(); session.refresh(z)
    audit(session, u.username, "zone.create", "zone", z.id, {"name_en": z.name_en})
    return z

@router.get("/assets")
def list_assets(request: Request, zone_id: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(Asset).order_by(Asset.created_at.desc())
    if zone_id:
        q = q.where(Asset.zone_id == zone_id)
    return session.exec(q).all()

@router.post("/assets")
def create_asset(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    a = Asset(
        zone_id=payload["zone_id"],
        name_ar=payload.get("name_ar",""),
        name_en=payload.get("name_en",""),
        material=payload.get("material","stone"),
        lat=float(payload.get("lat",0.0)),
        lon=float(payload.get("lon",0.0)),
    )
    session.add(a); session.commit(); session.refresh(a)
    audit(session, u.username, "asset.create", "asset", a.id, {"name_en": a.name_en})
    return a

# ---- Observations ingest (from worker) ----
@router.post("/internal/observations")
@limiter.limit(INTERNAL_INGEST_RATE_LIMIT)
def ingest_observation(request: Request, payload: dict, session: Session = Depends(get_session)):
    # Internal: trusted network in docker-compose
    require_internal(request)
    asset_id = payload.get("asset_id")
    if not asset_id:
        raise HTTPException(400, "asset_id required")
    asset = session.get(Asset, asset_id)
    if not asset:
        raise HTTPException(404, "asset not found")

    obs = Observation(
        asset_id=asset_id,
        ts=datetime.utcnow(),
        temp_c=float(payload.get("temp_c",0.0)),
        rh=float(payload.get("rh",0.0)),
        vibration=float(payload.get("vibration",0.0)),
    )
    session.add(obs); session.commit(); session.refresh(obs)

    # compute risk with recent observations
    # Pull last N points only (avoid loading entire history)
    recent = session.exec(
        select(Observation)
        .where(Observation.asset_id==asset_id)
        .order_by(Observation.ts.desc())
        .limit(480)
    ).all()
    recent = list(reversed(recent))
    obs_dicts = [{"temp_c": o.temp_c, "rh": o.rh, "vibration": o.vibration, "ts": o.ts.isoformat()} for o in recent]
    res = compute_risk(obs_dicts)

    threshold = float(os.getenv("RISK_ALERT_THRESHOLD","0.72"))
    created_alert = None
    if res.risk_score >= threshold and res.confidence >= 0.25:
        title_en = f"Risk detected for {asset.name_en}"
        title_ar = f"تم رصد مخاطر للأصل: {asset.name_ar}"
        al = Alert(
            asset_id=asset_id,
            taxonomy=res.taxonomy,
            severity=res.severity,
            risk_score=res.risk_score,
            confidence=res.confidence,
            title_ar=title_ar,
            title_en=title_en,
            decision_trace_json=json.dumps(res.trace, ensure_ascii=False),
        )
        session.add(al); session.commit(); session.refresh(al)
        created_alert = al

        # create case automatically
        c = Case(
            asset_id=asset_id,
            status="new",
            severity=res.severity,
            title_ar=title_ar,
            title_en=title_en,
            source_alert_id=al.id,
            summary_ar="تم إنشاء حالة تلقائيًا بناءً على بيانات الحساسات.",
            summary_en="Auto-created from sensor data.",
            meta_json=json.dumps(
                {
                    "auto_created": True,
                    "risk_score": float(res.risk_score),
                    "confidence": float(res.confidence),
                    "taxonomy": res.taxonomy,
                },
                ensure_ascii=False,
            ),
        )
        session.add(c); session.commit(); session.refresh(c)

        # notify reviewers (broadcast)
        n = Notification(level="warning",
                         title_ar="تنبيه مخاطر جديد", title_en="New risk alert",
                         body_ar=f"{title_ar} (score={al.risk_score:.2f})",
                         body_en=f"{title_en} (score={al.risk_score:.2f})")
        session.add(n); session.commit()
    return {"ok": True, "observation_id": obs.id, "risk": res.trace, "alert_id": (created_alert.id if created_alert else None)}

@router.get("/assets/{asset_id}/observations")
def get_observations(request: Request, asset_id: str, limit: int = 200, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    asset = session.get(Asset, asset_id)
    calib_weights = {}
    try:
        # precedence: zone -> material -> global
        if asset and asset.zone_id:
            zc = session.exec(select(CalibrationProfile).where(CalibrationProfile.scope_type=="zone", CalibrationProfile.scope_id==asset.zone_id).order_by(CalibrationProfile.created_at.desc())).first()
            if zc:
                calib_weights = json.loads(zc.weights_json or "{}")
        if (not calib_weights) and asset and asset.material:
            mc = session.exec(select(CalibrationProfile).where(CalibrationProfile.scope_type=="material", CalibrationProfile.scope_id==asset.material).order_by(CalibrationProfile.created_at.desc())).first()
            if mc:
                calib_weights = json.loads(mc.weights_json or "{}")
        if not calib_weights:
            gc = session.exec(select(CalibrationProfile).where(CalibrationProfile.scope_type=="global", CalibrationProfile.scope_id=="*").order_by(CalibrationProfile.created_at.desc())).first()
            if gc:
                calib_weights = json.loads(gc.weights_json or "{}")
    except Exception:
        calib_weights = {}

    obs = session.exec(select(Observation).where(Observation.asset_id==asset_id).order_by(Observation.ts.desc()).limit(limit)).all()
    return list(reversed(obs))

# ---- Alerts / Cases ----
@router.get("/alerts")
def list_alerts(request: Request, status: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(Alert).order_by(Alert.created_at.desc())
    if status:
        q = q.where(Alert.status == status)
    return session.exec(q).all()

@router.post("/alerts/{alert_id}/ack")
def acknowledge_alert(request: Request, alert_id: str, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    al = session.get(Alert, alert_id)
    if not al:
        raise HTTPException(404, "alert not found")
    al.status = "acknowledged"
    al.acknowledged_at = datetime.utcnow()
    session.add(al); session.commit()
    audit(session, u.username, "alert.ack", "alert", al.id)
    return {"ok": True}

@router.get("/cases")
def list_cases(request: Request, status: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(Case).order_by(Case.created_at.desc())
    if status:
        q = q.where(Case.status == status)
    return session.exec(q).all()

@router.post("/cases")
def create_case(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    c = Case(
        asset_id=payload["asset_id"],
        status=payload.get("status","new"),
        severity=payload.get("severity","warning"),
        title_ar=payload.get("title_ar",""),
        title_en=payload.get("title_en",""),
        summary_ar=payload.get("summary_ar",""),
        summary_en=payload.get("summary_en",""),
        meta_json=json.dumps(payload.get("meta", {}) or {}, ensure_ascii=False),
    )
    session.add(c); session.commit(); session.refresh(c)
    audit(session, u.username, "case.create", "case", c.id)
    return c

@router.post("/cases/{case_id}/status")
def update_case_status(request: Request, case_id: str, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    c = session.get(Case, case_id)
    if not c:
        raise HTTPException(404, "case not found")
    c.status = payload.get("status", c.status)
    session.add(c); session.commit()
    audit(session, u.username, "case.status", "case", c.id, {"status": c.status})
    return {"ok": True, "status": c.status}

@router.post("/cases/{case_id}/attachments")
def upload_case_attachment(
    request: Request,
    case_id: str,
    file: UploadFile = File(...),
    note: str = Form(default=""),
    session: Session = Depends(get_session),
):
    u = require_role("reviewer")(request, session)
    c = session.get(Case, case_id)
    if not c:
        raise HTTPException(404, "case not found")
    sd = storage_dir()
    fid = _uuid()
    safe_name = file.filename.replace("/", "_")
    dest = os.path.join(sd, f"{case_id}_{fid}_{safe_name}")
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)
    att = CaseAttachment(case_id=case_id, uploader=u.username, filename=safe_name, content_type=file.content_type or "", storage_path=dest, note=note)
    session.add(att); session.commit(); session.refresh(att)
    audit(session, u.username, "case.attachment", "case", case_id, {"filename": safe_name})
    return {"ok": True, "attachment_id": att.id}

@router.get("/cases/{case_id}/attachments")
def list_case_attachments(request: Request, case_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(CaseAttachment).where(CaseAttachment.case_id==case_id).order_by(CaseAttachment.uploaded_at.desc())
    return session.exec(q).all()

# ---- Tasks ----
@router.get("/tasks")
def list_tasks(request: Request, status: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(Task).order_by(Task.created_at.desc())
    if status:
        q = q.where(Task.status==status)
    return session.exec(q).all()

@router.post("/tasks")
def create_task(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    t = Task(
        type=payload.get("type","survey"),
        priority=payload.get("priority","medium"),
        status=payload.get("status","open"),
        asset_id=payload.get("asset_id"),
        case_id=payload.get("case_id"),
        title_ar=payload.get("title_ar","مهمة ميدانية"),
        title_en=payload.get("title_en","Field task"),
        details_ar=payload.get("details_ar",""),
        details_en=payload.get("details_en",""),
        assigned_to=payload.get("assigned_to"),
    )
    session.add(t); session.commit(); session.refresh(t)
    audit(session, u.username, "task.create", "task", t.id)
    return t

@router.post("/tasks/{task_id}/status")
def update_task_status(request: Request, task_id: str, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    t = session.get(Task, task_id)
    if not t:
        raise HTTPException(404, "task not found")
    t.status = payload.get("status", t.status)
    session.add(t); session.commit()
    audit(session, u.username, "task.status", "task", t.id, {"status": t.status})
    return {"ok": True, "status": t.status}

# ---- Notifications ----
@router.get("/notifications")
def list_notifications(request: Request, session: Session = Depends(get_session)):
    u = require_role("viewer")(request, session)
    q = select(Notification).order_by(Notification.created_at.desc()).limit(200)
    # if user_id filtering desired, use u.id; leaving broadcast for demo
    return session.exec(q).all()

@router.post("/notifications/{notif_id}/read")
def mark_read(request: Request, notif_id: str, session: Session = Depends(get_session)):
    u = require_role("viewer")(request, session)
    n = session.get(Notification, notif_id)
    if not n:
        raise HTTPException(404, "notification not found")
    n.read_at = datetime.utcnow()
    session.add(n); session.commit()
    audit(session, u.username, "notification.read", "notification", n.id)
    return {"ok": True}

# ---- Evidence Pack ----
@router.get("/cases/{case_id}/evidence.pdf")
def evidence_pdf(request: Request, case_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    c = session.get(Case, case_id)
    if not c:
        raise HTTPException(404, "case not found")
    asset = session.get(Asset, c.asset_id)
    al = None
    if c.source_alert_id:
        al = session.get(Alert, c.source_alert_id)
    alert_dict = {}
    if al:
        alert_dict = {
            "id": al.id, "risk_score": al.risk_score, "confidence": al.confidence, "taxonomy": al.taxonomy,
            "decision_trace": json.loads(al.decision_trace_json or "{}")
        }
    evidence = {
        "case": {"id": c.id, "status": c.status, "created_at": c.created_at.isoformat()},
        "asset": {"id": asset.id, "name_en": asset.name_en, "name_ar": asset.name_ar, "lat": asset.lat, "lon": asset.lon, "material": asset.material},
        "alert": alert_dict,
    }
    pdf = build_evidence_pdf(f"Wiqayah Evidence Pack — Case {c.id}", evidence)
    from fastapi.responses import Response
    return Response(content=pdf, media_type="application/pdf")


# ---- GIS / GeoJSON ----
@router.get("/geo/assets")
def geo_assets(request: Request, zone_id: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(Asset)
    if zone_id:
        q = q.where(Asset.zone_id == zone_id)
    assets = session.exec(q).all()
    features = []
    for a in assets:
        features.append({
            "type":"Feature",
            "geometry":{"type":"Point","coordinates":[a.lon, a.lat]},
            "properties":{"id":a.id,"name_ar":a.name_ar,"name_en":a.name_en,"material":a.material,"zone_id":a.zone_id},
        })
    return {"type":"FeatureCollection","features":features}

@router.get("/geo/zones")
def geo_zones(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    zones = session.exec(select(Zone)).all()
    features = []
    for z in zones:
        coords = [
            [z.min_lon, z.min_lat],
            [z.max_lon, z.min_lat],
            [z.max_lon, z.max_lat],
            [z.min_lon, z.max_lat],
            [z.min_lon, z.min_lat],
        ]
        features.append({
            "type":"Feature",
            "geometry":{"type":"Polygon","coordinates":[coords]},
            "properties":{"id":z.id,"name_ar":z.name_ar,"name_en":z.name_en,"region_code":z.region_code},
        })
    return {"type":"FeatureCollection","features":features}

# ---- Predictive AI (baseline forecast) ----
# ---- Predictive AI (Model Zoo v2) ----
@router.get("/assets/{asset_id}/risk/forecast")
def risk_forecast(request: Request, asset_id: str, horizon_hours: int = 24, preferred_model: str = "sarimax",
                  session: Session = Depends(get_session)):
    require_role("viewer")(request, session)

    asset = session.get(Asset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Calibration weights precedence: zone -> material -> global
    calib_weights: dict = {}
    try:
        if asset.zone_id:
            zc = session.exec(
                select(CalibrationProfile)
                .where(CalibrationProfile.scope_type=="zone", CalibrationProfile.scope_id==asset.zone_id)
                .order_by(CalibrationProfile.created_at.desc())
            ).first()
            if zc:
                calib_weights = json.loads(zc.weights_json or "{}")
        if (not calib_weights) and asset.material:
            mc = session.exec(
                select(CalibrationProfile)
                .where(CalibrationProfile.scope_type=="material", CalibrationProfile.scope_id==asset.material)
                .order_by(CalibrationProfile.created_at.desc())
            ).first()
            if mc:
                calib_weights = json.loads(mc.weights_json or "{}")
        if not calib_weights:
            gc = session.exec(
                select(CalibrationProfile)
                .where(CalibrationProfile.scope_type=="global")
                .order_by(CalibrationProfile.created_at.desc())
            ).first()
            if gc:
                calib_weights = json.loads(gc.weights_json or "{}")
    except Exception:
        session.rollback()

    # Window of observations
    obs = session.exec(
        select(Observation)
        .where(Observation.asset_id==asset_id)
        .order_by(Observation.ts.desc())
        .limit(2000)
    ).all()
    obs = list(reversed(obs))
    if len(obs) < 12:
        return {"asset_id": asset_id, "horizon_hours": horizon_hours, "curve": [], "note": "Not enough data yet"}

    # Static env vector (v1): derived from overlays
    env = compute_static_env_vector(float(asset.lon or 0.0), float(asset.lat or 0.0))

    # 1) compute per-point risk + components
    comp_series = {
        "hygrothermal": [],
        "salt_cycles": [],
        "corrosion": [],
        "anomaly_vibration": [],
        "anomaly_rh_trend": [],
        "anomaly_temp_trend": [],
    }
    combined_series: list[float] = []
    exog_series: list[list[float]] = []

    for o in obs[-720:]:  # last ~30 days if hourly
        payload = {
            "asset_id": o.asset_id,
            "ts": o.ts.isoformat()+"Z",
            "temp_c": o.temp_c,
            "rh": o.rh,
            "vibration": o.vibration,
            "salt_ppm": o.salt_ppm,
            "cl_ppm": o.cl_ppm,
        }
        res = compute_risk([payload], calibration={"weights": calib_weights} if calib_weights else None)
        combined_series.append(float(res.score))
        # map trace -> components (defensive)
        trace = res.trace or {}
        for k in list(comp_series.keys()):
            comp_series[k].append(float(trace.get(k, 0.0)))
        exog_series.append([float(env.get("coastal_exposure", 0.0))])

    steps = max(6, min(int(horizon_hours), 168))
    exog_future = [[float(env.get("coastal_exposure", 0.0))] for _ in range(steps)]

    # 2) model forecast from components (SARIMAX w/ exog by default)
    mz = model_zoo_forecast(
        comp_series,
        steps=steps,
        preferred=preferred_model,
        exog_series=exog_series if exog_series else None,
        exog_future=exog_future if exog_series else None,
    )

    curve = mz.get("curve", [])
    metrics = mz.get("metrics", {})
    params = mz.get("params", {})

    # 3) Fusion v1: fuse forecast with current measured risk (Gaussian/Kalman-style)
    latest_alert = session.exec(
        select(Alert).where(Alert.asset_id==asset_id).order_by(Alert.ts.desc()).limit(1)
    ).first()
    measured = float(latest_alert.risk_score) if latest_alert else float(combined_series[-1])

    fused_curve = []
    for i, pt in enumerate(curve):
        m_mean = float(pt.get("risk_score", 0.0))
        m_conf = float(pt.get("confidence", 0.6))
        m_var = max(1e-4, (1.0 - m_conf) * 0.25)
        meas_var = 0.06 if i == 0 else 0.15
        fused = gaussian_fuse(m_mean, m_var, measured, meas_var)
        conf = confidence_from_var(fused["var"])
        fused_curve.append({"h": pt.get("h", i+1), "risk_score": clamp01(fused["mean"]), "confidence": clamp01(conf)})
    curve = fused_curve

    # 4) register model run (monitoring / champion-challenger)
    try:
        mr = ModelRun(
            asset_id=asset_id,
            model=str(mz.get("model", preferred_model)),
            params_json=json.dumps(params, ensure_ascii=False),
            metrics_json=json.dumps(metrics, ensure_ascii=False),
        )
        session.add(mr)
        session.commit()
    except Exception:
        session.rollback()

    return {
        "asset_id": asset_id,
        "horizon_hours": steps,
        "model": mz.get("model", preferred_model),
        "env": env,
        "calibration": {"weights": calib_weights} if calib_weights else None,
        "curve": curve,
        "metrics": metrics,
    }
@router.get("/stats/national")
def national_stats(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    assets = session.exec(select(Asset)).all()
    alerts = session.exec(select(Alert)).all()
    cases = session.exec(select(Case)).all()
    open_alerts = sum(1 for a in alerts if a.status == "open")
    by_sev = {}
    for a in alerts:
        by_sev[a.severity] = by_sev.get(a.severity, 0) + 1
    by_case = {}
    for c in cases:
        by_case[c.status] = by_case.get(c.status, 0) + 1
    latest_risks = [float(a.risk_score) for a in sorted(alerts, key=lambda x: x.created_at)[-max(1, min(50, len(alerts))):]] if alerts else []
    avg_latest_risk = (sum(latest_risks)/len(latest_risks)) if latest_risks else 0.0
    return {
        "assets": len(assets),
        "alerts": len(alerts),
        "open_alerts": open_alerts,
        "alerts_by_severity": by_sev,
        "cases": len(cases),
        "cases_by_status": by_case,
        "avg_latest_risk": avg_latest_risk,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }

# ---- UNESCO/ICOMOS-ready Heritage Sites ----
@router.get("/sites")
def list_sites(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    return session.exec(select(HeritageSite).order_by(HeritageSite.created_at.desc())).all()

@router.post("/sites")
def create_site(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    s = HeritageSite(
        name_ar=payload.get("name_ar",""),
        name_en=payload.get("name_en",""),
        country_code=payload.get("country_code","SA"),
        ouv_summary_ar=payload.get("ouv_summary_ar",""),
        ouv_summary_en=payload.get("ouv_summary_en",""),
        attributes_json=json.dumps(payload.get("attributes", {}), ensure_ascii=False),
        threats_json=json.dumps(payload.get("threats", {}), ensure_ascii=False),
        monitoring_plan_json=json.dumps(payload.get("monitoring_plan", {}), ensure_ascii=False),
        zone_id=payload.get("zone_id"),
    )
    session.add(s); session.commit(); session.refresh(s)
    audit(session, u.username, "site.create", "site", s.id)
    return s

@router.get("/sites/{site_id}/soc.pdf")
def site_soc_pdf(request: Request, site_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    s = session.get(HeritageSite, site_id)
    if not s:
        raise HTTPException(404, "site not found")
    ns = national_stats(request, session)
    site_dict = {
        "id": s.id,
        "name_en": s.name_en,
        "ouv_summary_en": s.ouv_summary_en,
        "attributes": json.loads(s.attributes_json or "{}"),
        "threats": json.loads(s.threats_json or "{}"),
    }
    monitoring = json.loads(s.monitoring_plan_json or "{}")
    pdf = build_soc_pdf(f"State of Conservation — {s.name_en}", site_dict, monitoring, ns)
    from fastapi.responses import Response
    return Response(content=pdf, media_type="application/pdf")


# ---- GIS Advanced: Risk points + Environmental overlays + Spatial analytics ----
@router.get("/geo/risk")
def geo_risk(request: Request, zone_id: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    # Latest risk per asset: use latest open alert risk_score if exists; else 0
    q = select(Asset)
    if zone_id:
        q = q.where(Asset.zone_id == zone_id)
    assets = session.exec(q).all()

    # prefetch alerts for selected assets
    asset_ids = [a.id for a in assets]
    alerts = session.exec(select(Alert).where(Alert.asset_id.in_(asset_ids))).all() if asset_ids else []
    latest_by_asset = {}
    for al in sorted(alerts, key=lambda x: x.created_at):
        latest_by_asset[al.asset_id] = al

    features = []
    for a in assets:
        al = latest_by_asset.get(a.id)
        risk = float(al.risk_score) if al else 0.0
        sev = al.severity if al else "none"
        status = al.status if al else "none"
        features.append({
            "type":"Feature",
            "geometry":{"type":"Point","coordinates":[a.lon, a.lat]},
            "properties":{
                "id":a.id,"name_ar":a.name_ar,"name_en":a.name_en,
                "material":a.material,"zone_id":a.zone_id,
                "risk_score":risk,"severity":sev,"alert_status":status
            },
        })
    return {"type":"FeatureCollection","features":features}

@router.get("/geo/env_layers")
def geo_env_layers(request: Request):
    require_role("viewer")(request, None)
    # Static demo layers (replace with real datasets: coastline proximity, rainfall, wind, soil salinity)
    base = Path(__file__).resolve().parent.parent / "data" / "env_layers"
    layers = []
    if base.exists():
        for p in sorted(base.glob("*.geojson")):
            try:
                layers.append({"id": p.stem, "name": p.stem.replace("_"," ").title(), "geojson": json.loads(p.read_text(encoding="utf-8"))})
            except Exception:
                continue
    return {"layers": layers}

@router.get("/stats/risk_by_zone")
def risk_by_zone(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    zones = session.exec(select(Zone)).all()
    assets = session.exec(select(Asset)).all()
    alerts = session.exec(select(Alert)).all()

    latest = {}
    for a in sorted(alerts, key=lambda x: x.created_at):
        latest[a.asset_id] = a

    # aggregate
    zmap = {z.id: {"zone_id": z.id, "name_ar": z.name_ar, "name_en": z.name_en, "assets": 0, "avg_risk": 0.0, "high_risk": 0, "open_alerts": 0} for z in zones}
    sums = {z.id: 0.0 for z in zones}
    counts = {z.id: 0 for z in zones}

    for a in assets:
        zid = a.zone_id
        if zid not in zmap:
            continue
        zmap[zid]["assets"] += 1
        al = latest.get(a.id)
        r = float(al.risk_score) if al else 0.0
        sums[zid] += r
        counts[zid] += 1
        if al and al.status == "open":
            zmap[zid]["open_alerts"] += 1
        if r >= 0.75:
            zmap[zid]["high_risk"] += 1

    for zid in zmap.keys():
        if counts[zid] > 0:
            zmap[zid]["avg_risk"] = sums[zid] / counts[zid]
    rows = sorted(list(zmap.values()), key=lambda x: x["avg_risk"], reverse=True)
    return {"rows": rows, "generated_at": datetime.utcnow().isoformat()+"Z"}


# ---- Calibration Lab (weights) ----
def _get_calibration(session: Session, scope_type: str, scope_id: str):
    q = select(CalibrationProfile).where(CalibrationProfile.scope_type==scope_type, CalibrationProfile.scope_id==scope_id).order_by(CalibrationProfile.created_at.desc())
    return session.exec(q).first()

@router.get("/calibration")
def get_calibration(request: Request, zone_id: str | None = None, material: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    # precedence: zone -> material -> global
    if zone_id:
        z = _get_calibration(session, "zone", zone_id)
        if z: 
            return {"scope_type":"zone","scope_id":zone_id,"weights": json.loads(z.weights_json or "{}"), "note": z.note}
    if material:
        m = _get_calibration(session, "material", material)
        if m:
            return {"scope_type":"material","scope_id":material,"weights": json.loads(m.weights_json or "{}"), "note": m.note}
    g = _get_calibration(session, "global", "*")
    if g:
        return {"scope_type":"global","scope_id":"*","weights": json.loads(g.weights_json or "{}"), "note": g.note}
    return {"scope_type":"global","scope_id":"*","weights": {}, "note": ""}

@router.post("/calibration")
def set_calibration(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("admin")(request, session)
    scope_type = payload.get("scope_type","global")
    scope_id = payload.get("scope_id","*")
    weights = payload.get("weights", {})
    note = payload.get("note","")
    cp = CalibrationProfile(scope_type=scope_type, scope_id=scope_id, weights_json=json.dumps(weights, ensure_ascii=False), note=note)
    session.add(cp); session.commit(); session.refresh(cp)
    audit(session, u.username, "calibration.set", "calibration", cp.id)
    return {"ok": True, "id": cp.id}


# ---- AI Assistant (rules + optional LLM) ----
@router.get("/ai/cases/{case_id}/brief")
def ai_case_brief(request: Request, case_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    c = session.get(Case, case_id)
    if not c:
        raise HTTPException(404, "case not found")
    # related alerts and assets
    alerts = []
    if c.source_alert_id:
        al = session.get(Alert, c.source_alert_id)
        if al:
            alerts = [al]
    asset_ids = list({a.asset_id for a in alerts})
    assets = {}
    for aid in asset_ids:
        a = session.get(Asset, aid)
        if a:
            assets[aid] = {"id": a.id, "name_ar": a.name_ar, "name_en": a.name_en, "material": a.material, "zone_id": a.zone_id}
    case_dict = {"id": c.id, "status": c.status, "title_ar": c.title_ar, "title_en": c.title_en, "created_at": c.created_at.isoformat()}
    alerts_dict = [{"id": a.id, "asset_id": a.asset_id, "severity": a.severity, "status": a.status, "risk_score": float(a.risk_score), "created_at": a.created_at.isoformat()} for a in alerts]
    return build_case_brief(case_dict, alerts_dict, assets)


# ---- IoT bulk ingest (for gateways) ----
@router.post("/iot/ingest/bulk")
def iot_ingest_bulk(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("reviewer")(request, session)
    device_id = payload.get("device_id","")
    points = payload.get("points", [])  # [{asset_id, ts, temp_c, rh, vibration, salt_ppm?, cl_ppm?}, ...]
    if not device_id or not isinstance(points, list):
        raise HTTPException(400, "invalid payload")
    dev = session.exec(select(IoTDevice).where(IoTDevice.device_id==device_id)).first()
    if dev:
        dev.last_seen = datetime.utcnow()
        session.add(dev)
    added = 0
    for p in points[:2000]:
        try:
            obs = Observation(
                asset_id=p.get("asset_id"),
                ts=datetime.fromisoformat(p.get("ts")),
                temp_c=float(p.get("temp_c",0)),
                rh=float(p.get("rh",0)),
                vibration=float(p.get("vibration",0)),
            )
            session.add(obs)
            added += 1
        except Exception:
            continue
    session.commit()
    audit(session, u.username, "iot.ingest.bulk", "iot", device_id)
    return {"ok": True, "added": added, "device_id": device_id}


# ---- Model Zoo Monitor ----
@router.get("/models/runs")
def model_runs(request: Request, asset_id: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(ModelRun)
    if asset_id:
        q = q.where(ModelRun.asset_id==asset_id)
    q = q.order_by(ModelRun.created_at.desc()).limit(200)
    rows = session.exec(q).all()
    return [{
        "id": r.id, "asset_id": r.asset_id, "model": r.model,
        "params": json.loads(r.params_json or "{}"),
        "metrics": json.loads(r.metrics_json or "{}"),
        "created_at": r.created_at.isoformat()+"Z",
    } for r in rows]

@router.get("/models/champion")
def model_champion(request: Request, asset_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    rows = session.exec(select(ModelRun).where(ModelRun.asset_id==asset_id).order_by(ModelRun.created_at.desc()).limit(50)).all()
    best = None
    for r in rows:
        m = json.loads(r.metrics_json or "{}")
        rmse = float(m.get("rmse", 1e9))
        mae = float(m.get("mae", 1e9))
        score = (rmse, mae)
        if best is None or score < best[0]:
            best = (score, r, m)
    if not best:
        return {"asset_id": asset_id, "champion": None}
    r = best[1]; m = best[2]
    return {"asset_id": asset_id, "champion": {"id": r.id, "model": r.model, "metrics": m, "created_at": r.created_at.isoformat()+"Z"}}

# ---- Model Monitoring: thresholds + alerts ----
@router.get("/models/thresholds")
def get_model_thresholds(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    kv = session.get(SettingsKV, "model_thresholds")
    custom = json.loads(kv.value_json) if kv else {}
    return {"thresholds": merge_thresholds(custom), "custom": custom}

@router.post("/models/thresholds")
def set_model_thresholds(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("admin")(request, session)
    custom = payload.get("thresholds", {})
    kv = session.get(SettingsKV, "model_thresholds")
    if not kv:
        kv = SettingsKV(key="model_thresholds", value_json=json.dumps(custom, ensure_ascii=False))
    else:
        kv.value_json = json.dumps(custom, ensure_ascii=False)
        kv.updated_at = datetime.utcnow()
    session.add(kv); session.commit()
    audit(session, u.username, "models.thresholds.set", "models", "model_thresholds")
    return {"ok": True}

@router.get("/models/alerts")
def list_model_alerts(request: Request, asset_id: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(ModelAlert).order_by(ModelAlert.created_at.desc())
    if asset_id:
        q = q.where(ModelAlert.asset_id == asset_id)
    rows = session.exec(q).all()
    return [{"id": r.id, "scope": r.scope, "asset_id": r.asset_id, "kind": r.kind, "message": r.message, "meta": json.loads(r.meta_json or "{}"), "created_at": r.created_at.isoformat()+"Z"} for r in rows[:200]]


@router.post("/models/evaluate")
def evaluate_models(request: Request, asset_id: str | None = None, session: Session = Depends(get_session)):
    u = require_role("admin")(request, session)
    kv = session.get(SettingsKV, "model_thresholds")
    thresholds = merge_thresholds(json.loads(kv.value_json) if kv else {})
    # pick recent runs (global or per asset)
    q = select(ModelRun).order_by(ModelRun.created_at.desc())
    if asset_id:
        q = q.where(ModelRun.asset_id == asset_id)
    runs = session.exec(q).all()

    # aggregate by model: best rmse in lookback
    best = {}
    for r in runs[:500]:
        try:
            metrics = json.loads(r.metrics_json or "{}")
        except Exception:
            metrics = {}
        rmse = float(metrics.get("rmse", 1e9))
        if r.model not in best or rmse < best[r.model]["rmse"]:
            best[r.model] = {"rmse": rmse, "run_id": r.id, "created_at": r.created_at.isoformat()+"Z"}

    # choose champion = sarimax if exists else fallback_ar1
    champion_name = "sarimax" if "sarimax" in best else ("fallback_ar1" if "fallback_ar1" in best else (list(best.keys())[0] if best else None))
    if not champion_name:
        return {"ok": False, "reason": "no runs"}
    champion = best[champion_name]
    # challenger = best other model (if any)
    challenger_name = None
    for k in best.keys():
        if k != champion_name:
            challenger_name = k
            break

    created = []
    if should_alert(champion, thresholds):
        msg = f"Champion RMSE too high: {champion['rmse']:.3f} > {thresholds['champion_rmse_max']:.3f}"
        ma = ModelAlert(scope="asset" if asset_id else "global", asset_id=asset_id, kind="degradation", message=msg,
                        meta_json=json.dumps({"champion": champion, "thresholds": thresholds}, ensure_ascii=False))
        session.add(ma); session.commit(); session.refresh(ma)
        created.append({"id": ma.id, "kind": ma.kind})

    if challenger_name and should_promote(champion, best[challenger_name], thresholds):
        msg = f"Challenger better than champion by >= {thresholds['challenger_improve_rmse']:.3f} RMSE"
        ma = ModelAlert(scope="asset" if asset_id else "global", asset_id=asset_id, kind="promotion", message=msg,
                        meta_json=json.dumps({"champion": champion, "challenger": best[challenger_name], "thresholds": thresholds}, ensure_ascii=False))
        session.add(ma); session.commit(); session.refresh(ma)
        created.append({"id": ma.id, "kind": ma.kind})

    audit(session, u.username, "models.evaluate", "models", asset_id or "*")
    return {"ok": True, "thresholds": thresholds, "champion": {"name": champion_name, **champion}, "challenger": {"name": challenger_name, **(best.get(challenger_name) or {})}, "alerts_created": created}


# ---- Fusion variance calibration ----
DEFAULT_FUSION_VARIANCES = {"model": 1.0, "sensor": 1.0, "env": 1.0, "field": 1.0}

@router.get("/fusion/variances")
def get_fusion_variances(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    kv = session.get(SettingsKV, "fusion_variances")
    custom = json.loads(kv.value_json) if kv else {}
    out = dict(DEFAULT_FUSION_VARIANCES)
    out.update({k: float(v) for k,v in custom.items() if k in out})
    return {"variances": out, "custom": custom}

@router.post("/fusion/variances")
def set_fusion_variances(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("admin")(request, session)
    custom = payload.get("variances", {})
    kv = session.get(SettingsKV, "fusion_variances")
    if not kv:
        kv = SettingsKV(key="fusion_variances", value_json=json.dumps(custom, ensure_ascii=False))
    else:
        kv.value_json = json.dumps(custom, ensure_ascii=False)
        kv.updated_at = datetime.utcnow()
    session.add(kv); session.commit()
    audit(session, u.username, "fusion.variances.set", "fusion", "fusion_variances")
    return {"ok": True}


@router.post("/env/refresh")
def env_refresh(request: Request, zone_id: str | None = None, session: Session = Depends(get_session)):
    u = require_role("admin")(request, session)
    if not zone_id:
        return {"ok": False, "reason": "zone_id required"}
    zone = session.get(Zone, zone_id)
    if not zone:
        return {"ok": False, "reason": "zone not found"}
    res = refresh_zone_env(session, zone, days_back=14, days_forward=7)
    audit(session, u.username, "env.refresh", "zone", zone_id)
    return res


@router.post("/field/visits/batch")
def field_visits_batch(request: Request, payload: dict, session: Session = Depends(get_session)):
    u = require_role("viewer")(request, session)
    visits = payload.get("visits", [])
    saved = 0
    for v in visits[:500]:
        try:
            fv = FieldVisit(
                asset_id=v.get("asset_id",""),
                user=u.username,
                ts_client=datetime.fromisoformat(v.get("ts_client").replace("Z","+00:00")),
                lat=float(v.get("lat",0.0)),
                lon=float(v.get("lon",0.0)),
                accuracy_m=float(v.get("accuracy_m",0.0)),
                severity_hint=float(v.get("severity_hint",0.0)),
                notes=str(v.get("notes",""))[:4000],
                media_json=json.dumps(v.get("media",[]), ensure_ascii=False),
                proof_json=json.dumps(v.get("proof",{}), ensure_ascii=False),
            )
            if fv.asset_id:
                session.add(fv)
                saved += 1
        except Exception:
            continue
    session.commit()
    audit(session, u.username, "field.visits.batch", "field", str(saved))
    return {"ok": True, "saved": saved}

@router.get("/field/visits")
def list_field_visits(request: Request, asset_id: str | None = None, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    q = select(FieldVisit).order_by(FieldVisit.ts_server.desc())
    if asset_id:
        q = q.where(FieldVisit.asset_id == asset_id)
    rows = session.exec(q).all()
    return [{"id": r.id, "asset_id": r.asset_id, "user": r.user, "ts_client": r.ts_client.isoformat()+"Z",
             "ts_server": r.ts_server.isoformat()+"Z", "lat": r.lat, "lon": r.lon, "accuracy_m": r.accuracy_m,
             "severity_hint": r.severity_hint, "notes": r.notes, "media": json.loads(r.media_json or "[]"),
             "proof": json.loads(r.proof_json or "{}")} for r in rows[:300]]


# ---- Offline Tiles (MBTiles) ----
from fastapi.responses import Response
from ..services.mbtiles import get_tile as mb_get_tile
import os

@router.get("/tiles/{z}/{x}/{y}.png")
def tiles_png(request: Request, z: int, x: int, y: int, session: Session = Depends(get_session)):
    # viewer role (tiles are operational UI)
    require_role("viewer")(request, session)
    path = os.getenv("MBTILES_PATH", "/data/tiles.mbtiles")
    data = mb_get_tile(path, z, x, y)
    if not data:
        # Safe fallback: 404 (user can provide MBTiles file). Avoid proxying public tiles in prod by default.
        return Response(status_code=404, content=b"")
    # PNG/JPEG sniff
    ctype = "image/png"
    if len(data) > 2 and data[0:2] == b"\xff\xd8":
        ctype = "image/jpeg"
    return Response(content=data, media_type=ctype, headers={"Cache-Control":"public, max-age=86400"})


@router.get("/geo/field_visits")
def geo_field_visits(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    rows = session.exec(select(FieldVisit).order_by(FieldVisit.ts_server.desc()).limit(5000)).all()
    feats = []
    for v in rows:
        a = session.get(Asset, v.asset_id)
        props = {
            "id": v.id,
            "asset_id": v.asset_id,
            "user": v.user,
            "ts": v.ts_server.isoformat()+"Z",
            "severity_hint": float(v.severity_hint or 0.0),
            "accuracy_m": float(v.accuracy_m or 0.0),
        }
        if a:
            props.update({"name_ar": a.name_ar, "name_en": a.name_en, "zone_id": a.zone_id})
        feats.append({"type":"Feature","properties":props,"geometry":{"type":"Point","coordinates":[v.lon, v.lat]}})
    return {"type":"FeatureCollection","features":feats}


# ---- Vector Packs (PMTiles) ----
from fastapi.responses import Response
from ..services.rangefile import read_range
import glob

@router.get("/vectorpacks")
def list_vectorpacks(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    base = os.getenv("VECTORPACKS_DIR", "/data/vectorpacks")
    os.makedirs(base, exist_ok=True)
    packs = []
    for p in sorted(glob.glob(os.path.join(base, "*.pmtiles"))):
        packs.append({"name": os.path.basename(p), "bytes": os.path.getsize(p)})
    return {"packs": packs, "dir": base}

@router.get("/vectorpacks/{name}")
def get_vectorpack(request: Request, name: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    base = os.getenv("VECTORPACKS_DIR", "/data/vectorpacks")
    path = os.path.join(base, name)
    if not os.path.exists(path):
        return Response(status_code=404, content=b"")
    rr = read_range(path, request.headers.get("range"))
    headers = {"Cache-Control":"public, max-age=86400", **rr.headers}
    return Response(status_code=rr.status, content=rr.body, media_type="application/octet-stream", headers=headers)

@router.get("/vectorpacks/full/{name}")
def download_vectorpack_full(request: Request, name: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    base = os.getenv("VECTORPACKS_DIR", "/data/vectorpacks")
    path = os.path.join(base, name)
    if not os.path.exists(path):
        return Response(status_code=404, content=b"")
    with open(path, "rb") as f:
        data = f.read()
    return Response(content=data, media_type="application/octet-stream", headers={"Cache-Control":"no-store"})


# ---- Vector Packs Manifest (regions + versions) ----
import json

def _vp_parse_name(fname: str):
    # convention: <region>__v<version>.pmtiles OR <region>.pmtiles
    base = os.path.basename(fname)
    m = re.match(r"^(.+?)__v([0-9A-Za-z\.\-]+)\.pmtiles$", base)
    if m:
        return m.group(1), m.group(2)
    if base.endswith(".pmtiles"):
        return base[:-8], "0"
    return base, "0"

def _vp_manifest_path(base_dir: str):
    return os.path.join(base_dir, "manifest.json")

def _vp_load_manifest(base_dir: str):
    p = _vp_manifest_path(base_dir)
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def _vp_save_manifest(base_dir: str, manifest: dict):
    p = _vp_manifest_path(base_dir)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

@router.get("/vectorpacks/manifest")
def vectorpacks_manifest(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    base = os.getenv("VECTORPACKS_DIR", "/data/vectorpacks")
    os.makedirs(base, exist_ok=True)

    packs = []
    for p in sorted(glob.glob(os.path.join(base, "*.pmtiles"))):
        region, ver = _vp_parse_name(p)
        packs.append({
            "name": os.path.basename(p),
            "region": region,
            "version": ver,
            "bytes": os.path.getsize(p)
        })

    manifest = _vp_load_manifest(base)
    active = manifest.get("active", {})
    return {"packs": packs, "active": active}

@router.post("/vectorpacks/activate")
def vectorpacks_activate(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role("admin")(request, session)
    base = os.getenv("VECTORPACKS_DIR", "/data/vectorpacks")
    os.makedirs(base, exist_ok=True)

    region = payload.get("region") or ""
    name = payload.get("name") or ""
    if not region or not name:
        return {"error": "region_and_name_required"}

    path = os.path.join(base, name)
    if not os.path.exists(path):
        return {"error": "pack_not_found"}

    manifest = _vp_load_manifest(base)
    manifest.setdefault("active", {})
    manifest["active"][region] = name
    _vp_save_manifest(base, manifest)
    return {"ok": True, "active": manifest["active"]}
