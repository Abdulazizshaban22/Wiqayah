from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlmodel import Session, select
from typing import Optional, Dict, Any
import uuid
from datetime import datetime

from app.db import get_session
from app.security import require_role
from app.governance_v10 import audit_event
from app.models_ich_v9 import (
    ICHInventoryRecord, ICHCommunitySession, ICHConsentMatrix, ICHTranscript, ICHKnowledgeUnit
)

router = APIRouter(prefix="/api/v1/ich", tags=["ICH v9"])


def _require_tenant(tenant_id: uuid.UUID):
    if not tenant_id:
        raise HTTPException(status_code=400, detail="tenant_id is required")


@router.post("/inventory/records")
def create_inventory_record(request: Request, payload: Dict[str, Any], session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    tenant_id = uuid.UUID(payload["tenant_id"])
    _require_tenant(tenant_id)
    rec = ICHInventoryRecord(
        tenant_id=tenant_id,
        workspace_id=uuid.UUID(payload["workspace_id"]) if payload.get("workspace_id") else None,
        ich_element_id=uuid.UUID(payload["ich_element_id"]),
        inventory_method=payload["inventory_method"],
        community_participation=payload.get("community_participation", {}),
        risks=payload.get("risks", {}),
        safeguarding_needs=payload.get("safeguarding_needs", {}),
        created_by=uuid.UUID(payload["created_by"]) if payload.get("created_by") else None,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    session.add(rec)
    session.commit()
    session.refresh(rec)
    audit_event(session, tenant_id, action='ich.inventory.create', object_type='ich_inventory_record', object_id=rec.id, actor_id=rec.created_by)
    return rec


@router.get("/inventory/records")
def list_inventory_records(
    request: Request,
    tenant_id: uuid.UUID = Query(...),
    ich_element_id: Optional[uuid.UUID] = Query(None),
    workspace_id: Optional[uuid.UUID] = Query(None),
    session: Session = Depends(get_session),
):
    require_role('viewer')(request, session)
    _require_tenant(tenant_id)
    stmt = select(ICHInventoryRecord).where(ICHInventoryRecord.tenant_id == tenant_id)
    if workspace_id:
        stmt = stmt.where(ICHInventoryRecord.workspace_id == workspace_id)
    if ich_element_id:
        stmt = stmt.where(ICHInventoryRecord.ich_element_id == ich_element_id)
    return session.exec(stmt.order_by(ICHInventoryRecord.created_at.desc())).all()


@router.post("/community/sessions")
def create_community_session(request: Request, payload: Dict[str, Any], session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    tenant_id = uuid.UUID(payload["tenant_id"])
    _require_tenant(tenant_id)
    obj = ICHCommunitySession(
        tenant_id=tenant_id,
        workspace_id=uuid.UUID(payload["workspace_id"]) if payload.get("workspace_id") else None,
        community_id=uuid.UUID(payload["community_id"]) if payload.get("community_id") else None,
        ich_element_id=uuid.UUID(payload["ich_element_id"]) if payload.get("ich_element_id") else None,
        held_at=payload.get("held_at"),
        # location can be passed as WKT; geoalchemy2 will accept WKT string for POINT
        location=payload.get("location_wkt"),
        minutes_evidence_id=uuid.UUID(payload["minutes_evidence_id"]) if payload.get("minutes_evidence_id") else None,
        attendance=payload.get("attendance", {}),
        outcomes=payload.get("outcomes", {}),
        created_at=datetime.utcnow(),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


@router.get("/community/sessions")
def list_community_sessions(
    request: Request,
    tenant_id: uuid.UUID = Query(...),
    community_id: Optional[uuid.UUID] = Query(None),
    ich_element_id: Optional[uuid.UUID] = Query(None),
    session: Session = Depends(get_session),
):
    require_role('viewer')(request, session)
    _require_tenant(tenant_id)
    stmt = select(ICHCommunitySession).where(ICHCommunitySession.tenant_id == tenant_id)
    if community_id:
        stmt = stmt.where(ICHCommunitySession.community_id == community_id)
    if ich_element_id:
        stmt = stmt.where(ICHCommunitySession.ich_element_id == ich_element_id)
    return session.exec(stmt.order_by(ICHCommunitySession.created_at.desc())).all()


@router.post("/consent/matrix")
def create_consent_matrix(request: Request, payload: Dict[str, Any], session: Session = Depends(get_session)):
    require_role('ops')(request, session)
    tenant_id = uuid.UUID(payload["tenant_id"])
    _require_tenant(tenant_id)
    obj = ICHConsentMatrix(
        tenant_id=tenant_id,
        workspace_id=uuid.UUID(payload["workspace_id"]) if payload.get("workspace_id") else None,
        subject_type=payload["subject_type"],
        subject_id=uuid.UUID(payload["subject_id"]),
        allowed_uses=payload.get("allowed_uses", []),
        restricted_uses=payload.get("restricted_uses", []),
        expires_at=payload.get("expires_at"),
        evidence_item_id=uuid.UUID(payload["evidence_item_id"]) if payload.get("evidence_item_id") else None,
        created_at=datetime.utcnow(),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


@router.get("/consent/matrix")
def list_consent_matrix(
    request: Request,
    tenant_id: uuid.UUID = Query(...),
    subject_type: Optional[str] = Query(None),
    subject_id: Optional[uuid.UUID] = Query(None),
    session: Session = Depends(get_session),
):
    require_role('viewer')(request, session)
    _require_tenant(tenant_id)
    stmt = select(ICHConsentMatrix).where(ICHConsentMatrix.tenant_id == tenant_id)
    if subject_type:
        stmt = stmt.where(ICHConsentMatrix.subject_type == subject_type)
    if subject_id:
        stmt = stmt.where(ICHConsentMatrix.subject_id == subject_id)
    return session.exec(stmt.order_by(ICHConsentMatrix.created_at.desc())).all()


@router.post("/transcripts")
def create_transcript(request: Request, payload: Dict[str, Any], session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    tenant_id = uuid.UUID(payload["tenant_id"])
    _require_tenant(tenant_id)
    obj = ICHTranscript(
        tenant_id=tenant_id,
        workspace_id=uuid.UUID(payload["workspace_id"]) if payload.get("workspace_id") else None,
        ich_element_id=uuid.UUID(payload["ich_element_id"]) if payload.get("ich_element_id") else None,
        evidence_item_id=uuid.UUID(payload["evidence_item_id"]),
        language=payload.get("language"),
        dialect_hint=payload.get("dialect_hint"),
        transcript_text=payload.get("transcript_text"),
        tokens_meta=payload.get("tokens_meta", {}),
        created_at=datetime.utcnow(),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


@router.get("/transcripts")
def list_transcripts(
    request: Request,
    tenant_id: uuid.UUID = Query(...),
    ich_element_id: Optional[uuid.UUID] = Query(None),
    session: Session = Depends(get_session),
):
    require_role('viewer')(request, session)
    _require_tenant(tenant_id)
    stmt = select(ICHTranscript).where(ICHTranscript.tenant_id == tenant_id)
    if ich_element_id:
        stmt = stmt.where(ICHTranscript.ich_element_id == ich_element_id)
    return session.exec(stmt.order_by(ICHTranscript.created_at.desc())).all()


@router.post("/knowledge-units")
def create_knowledge_unit(request: Request, payload: Dict[str, Any], session: Session = Depends(get_session)):
    require_role('reviewer')(request, session)
    tenant_id = uuid.UUID(payload["tenant_id"])
    _require_tenant(tenant_id)
    obj = ICHKnowledgeUnit(
        tenant_id=tenant_id,
        workspace_id=uuid.UUID(payload["workspace_id"]) if payload.get("workspace_id") else None,
        ich_element_id=uuid.UUID(payload["ich_element_id"]) if payload.get("ich_element_id") else None,
        unit_type=payload["unit_type"],
        value=payload["value"],
        confidence=payload.get("confidence"),
        source_evidence_id=uuid.UUID(payload["source_evidence_id"]) if payload.get("source_evidence_id") else None,
        created_at=datetime.utcnow(),
    )
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


@router.get("/knowledge-units")
def list_knowledge_units(
    request: Request,
    tenant_id: uuid.UUID = Query(...),
    ich_element_id: Optional[uuid.UUID] = Query(None),
    unit_type: Optional[str] = Query(None),
    session: Session = Depends(get_session),
):
    require_role('viewer')(request, session)
    _require_tenant(tenant_id)
    stmt = select(ICHKnowledgeUnit).where(ICHKnowledgeUnit.tenant_id == tenant_id)
    if ich_element_id:
        stmt = stmt.where(ICHKnowledgeUnit.ich_element_id == ich_element_id)
    if unit_type:
        stmt = stmt.where(ICHKnowledgeUnit.unit_type == unit_type)
    return session.exec(stmt.order_by(ICHKnowledgeUnit.created_at.desc())).all()
