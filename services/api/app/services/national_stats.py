from __future__ import annotations
from datetime import datetime, timedelta
from sqlmodel import Session, select
from ..models import Asset, Zone, Alert, Case, FieldVisit, MonitoringReport, ModelRun

def compute_stats(session: Session):
    assets = session.exec(select(Asset)).all()
    zones = session.exec(select(Zone)).all()
    open_cases = session.exec(select(Case).where(Case.status!="closed")).all()
    active_alerts = session.exec(select(Alert).where(Alert.status!="resolved")).all()

    now = datetime.utcnow()
    since = now - timedelta(days=7)
    visits = session.exec(select(FieldVisit)).all()
    v7 = [v for v in visits if getattr(v, "ts_server", None) and v.ts_server >= since]

    runs = session.exec(select(ModelRun).order_by(ModelRun.ts_end.desc())).all()
    champ = runs[0] if runs else None

    reports = session.exec(select(MonitoringReport).order_by(MonitoringReport.created_at.desc())).all()

    return {
        "counts": {
            "assets": len(assets),
            "zones": len(zones),
            "active_alerts": len(active_alerts),
            "open_cases": len(open_cases),
            "field_visits_7d": len(v7),
            "monitoring_reports": len(reports),
        },
        "champion_model": {
            "model": getattr(champ, "model_name", None),
            "metric": getattr(champ, "metric_value", None),
            "ts": getattr(champ, "ts_end", None).isoformat()+"Z" if getattr(champ, "ts_end", None) else None,
        }
    }
