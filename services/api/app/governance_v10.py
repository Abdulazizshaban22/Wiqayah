from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime
import uuid

from sqlmodel import Session, select
from fastapi import HTTPException

from app.models_governance_v10 import AuditLog
from app.models_ich_v9 import ICHConsentMatrix

EXPLICIT_USES = {"publish", "share", "train_ai", "export"}

def audit_event(
    session: Session,
    tenant_id: uuid.UUID,
    action: str,
    object_type: str,
    object_id: Optional[uuid.UUID] = None,
    actor_id: Optional[uuid.UUID] = None,
    meta: Optional[Dict[str, Any]] = None,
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

def check_consent(session: Session, tenant_id: uuid.UUID, subject_type: str, subject_id: uuid.UUID, use: str) -> bool:
    stmt = (
        select(ICHConsentMatrix)
        .where(
            ICHConsentMatrix.tenant_id == tenant_id,
            ICHConsentMatrix.subject_type == subject_type,
            ICHConsentMatrix.subject_id == subject_id,
        )
        .order_by(ICHConsentMatrix.created_at.desc())
    )
    cm = session.exec(stmt).first()

    if use in EXPLICIT_USES:
        if not cm:
            return False
        if cm.expires_at and cm.expires_at < datetime.utcnow():
            return False
        if use in (cm.restricted_uses or []):
            return False
        return use in (cm.allowed_uses or [])

    if cm and use in (cm.restricted_uses or []):
        return False
    return True

def enforce_consent_or_403(session: Session, tenant_id: uuid.UUID, subject_type: str, subject_id: uuid.UUID, use: str):
    ok = check_consent(session, tenant_id, subject_type, subject_id, use)
    if not ok:
        raise HTTPException(status_code=403, detail=f"Consent denied for use='{use}' on {subject_type}:{subject_id}")
