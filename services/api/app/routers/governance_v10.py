from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from ..db import get_session
from ..models_governance_v10 import AuditLog, ExportRequest, PDPLConsentGrant
from ..security import require_role
from ..settings import settings

router = APIRouter(prefix="/governance/v10", tags=["governance-v10"])


def audit_event(
    session: Session,
    tenant_id: uuid.UUID,
    action: str,
    object_type: str,
    object_id: Optional[uuid.UUID] = None,
    actor_id: Optional[uuid.UUID] = None,
    meta: Optional[dict] = None,
):
    ev = AuditLog(
        tenant_id=tenant_id,
        actor_id=actor_id,
        action=action,
        object_type=object_type,
        object_id=object_id,
        meta=meta or {},
        created_at=datetime.utcnow(),
    )
    session.add(ev)
    session.commit()
    return ev


def enforce_ich_consent(session: Session, tenant_id: uuid.UUID, object_type: str, object_id: uuid.UUID, purpose: str) -> None:
    """ICH export gate: require an approved export request before generating exports."""

    q = select(ExportRequest).where(
        ExportRequest.tenant_id == tenant_id,
        ExportRequest.object_type == object_type,
        ExportRequest.object_id == object_id,
        ExportRequest.purpose == purpose,
        ExportRequest.status == "approved",
    )
    ok = session.exec(q).first()
    if not ok:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "ICH_EXPORT_CONSENT_REQUIRED",
                "message": "Export requires an approved ICH governance request.",
                "hint": "Create an export request at /governance/v10/export-requests and approve it.",
            },
        )


# ----------------------- Audit -----------------------

@router.get("/audit")
def list_audit(request: Request, session: Session = Depends(get_session), limit: int = 100):
    require_role("ops")(request, session)
    q = select(AuditLog).where(AuditLog.tenant_id == settings.default_tenant_uuid).order_by(AuditLog.created_at.desc()).limit(limit)
    return session.exec(q).all()


# ----------------------- ICH Export Requests -----------------------

@router.post("/export-requests")
def create_export_request(request: Request, payload: dict, session: Session = Depends(get_session)):
    p = require_role("reviewer")(request, session)
    try:
        object_id = uuid.UUID(str(payload.get("object_id")))
    except Exception:
        raise HTTPException(400, detail="object_id must be a uuid")

    er = ExportRequest(
        tenant_id=settings.default_tenant_uuid,
        workspace_id=None,
        object_type=str(payload.get("object_type") or ""),
        object_id=object_id,
        purpose=str(payload.get("purpose") or "public_release"),
        destination_country=payload.get("destination_country"),
        destination_org=payload.get("destination_org"),
        status="pending",
        requested_by=_try_uuid(p.sub),
        approved_by=None,
        decision_reason=None,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    session.add(er)
    session.commit()
    session.refresh(er)

    audit_event(session, settings.default_tenant_uuid, "export_request.create", "export_request", er.id, _try_uuid(p.sub), {"object_type": er.object_type, "object_id": str(er.object_id)})
    return er


@router.post("/export-requests/{req_id}/approve")
def approve_export_request(req_id: str, request: Request, payload: dict, session: Session = Depends(get_session)):
    p = require_role("ops")(request, session)
    try:
        rid = uuid.UUID(req_id)
    except Exception:
        raise HTTPException(400, detail="invalid req_id")

    er = session.get(ExportRequest, rid)
    if not er or er.tenant_id != settings.default_tenant_uuid:
        raise HTTPException(404, detail="not found")

    er.status = "approved"
    er.approved_by = _try_uuid(p.sub)
    er.decision_reason = payload.get("reason")
    er.updated_at = datetime.utcnow()
    session.add(er)
    session.commit()

    audit_event(session, settings.default_tenant_uuid, "export_request.approve", "export_request", er.id, _try_uuid(p.sub), {"reason": er.decision_reason})
    return {"ok": True, "id": str(er.id)}


@router.get("/export-requests")
def list_export_requests(request: Request, session: Session = Depends(get_session), status: Optional[str] = None, limit: int = 100):
    require_role("reviewer")(request, session)
    q = select(ExportRequest).where(ExportRequest.tenant_id == settings.default_tenant_uuid)
    if status:
        q = q.where(ExportRequest.status == status)
    q = q.order_by(ExportRequest.created_at.desc()).limit(limit)
    return session.exec(q).all()


# ----------------------- PDPL Consent Grants -----------------------

@router.post("/pdpl/consents")
def grant_pdpl_consent(request: Request, payload: dict, session: Session = Depends(get_session)):
    p = require_role("ops")(request, session)
    subject_type = str(payload.get("subject_type") or payload.get("data_subject") or "data_subject")
    subject_id = str(payload.get("subject_id") or "").strip()
    purpose = str(payload.get("purpose") or "processing")
    if not subject_id:
        raise HTTPException(400, detail="subject_id required")

    expires_at = payload.get("expires_at")
    expires_dt = None
    if expires_at:
        try:
            expires_dt = datetime.fromisoformat(str(expires_at))
        except Exception:
            raise HTTPException(400, detail="expires_at must be ISO datetime")

    g = PDPLConsentGrant(
        tenant_id=settings.default_tenant_uuid,
        subject_type=subject_type,
        subject_id=subject_id,
        purpose=purpose,
        scope=payload.get("scope") or {},
        granted_by=_try_uuid(p.sub),
        granted_at=datetime.utcnow(),
        expires_at=expires_dt,
        evidence_url=str(payload.get("evidence_url") or ""),
    )
    session.add(g)
    session.commit()
    session.refresh(g)

    audit_event(session, settings.default_tenant_uuid, "pdpl.consent.grant", "pdpl_consent", g.id, _try_uuid(p.sub), {"subject_type": subject_type, "subject_id": subject_id, "purpose": purpose})
    return g


@router.post("/pdpl/check")
def check_pdpl_consent(request: Request, payload: dict, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    subject_type = str(payload.get("subject_type") or payload.get("data_subject") or "data_subject")
    subject_id = str(payload.get("subject_id") or "").strip()
    purpose = str(payload.get("purpose") or "processing")
    if not subject_id:
        raise HTTPException(400, detail="subject_id required")

    q = select(PDPLConsentGrant).where(
        PDPLConsentGrant.tenant_id == settings.default_tenant_uuid,
        PDPLConsentGrant.subject_type == subject_type,
        PDPLConsentGrant.subject_id == subject_id,
        PDPLConsentGrant.purpose == purpose,
    ).order_by(PDPLConsentGrant.granted_at.desc())
    g = session.exec(q).first()
    if not g:
        return {"ok": False, "reason": "missing"}
    if g.expires_at and g.expires_at < datetime.utcnow():
        return {"ok": False, "reason": "expired", "expires_at": g.expires_at.isoformat()}
    return {"ok": True, "grant_id": str(g.id), "expires_at": g.expires_at.isoformat() if g.expires_at else None}


def _try_uuid(value: Optional[str]) -> Optional[uuid.UUID]:
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except Exception:
        return None
