"""Wiqayah Heritage OS v10 — Governance (Audit + Export Gate)"""

from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime
import uuid

from sqlmodel import SQLModel, Field, Column
from sqlalchemy.dialects.postgresql import JSONB, UUID


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    actor_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    action: str = Field(nullable=False, index=True)
    object_type: str = Field(nullable=False, index=True)
    object_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    meta: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class ExportRequest(SQLModel, table=True):
    __tablename__ = "export_requests"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    object_type: str = Field(nullable=False, index=True)
    object_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    purpose: str = Field(nullable=False)
    destination_country: Optional[str] = Field(default=None)
    destination_org: Optional[str] = Field(default=None)

    status: str = Field(default="pending", index=True)
    requested_by: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    approved_by: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    decision_reason: Optional[str] = Field(default=None)

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class PDPLConsentGrant(SQLModel, table=True):
    """PDPL consent grant registry.

    This is intentionally generic: it can represent consent from a data subject
    for a specific purpose/use, with optional scope and evidence.
    """

    __tablename__ = "pdpl_consent_grants"

    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    subject_type: str = Field(default="data_subject", nullable=False, index=True)
    subject_id: str = Field(nullable=False, index=True)

    purpose: str = Field(nullable=False, index=True)
    scope: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))

    granted_by: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    granted_at: datetime = Field(default_factory=datetime.utcnow, nullable=False, index=True)
    expires_at: Optional[datetime] = Field(default=None, index=True)

    evidence_url: str = Field(default="")
