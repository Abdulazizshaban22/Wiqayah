"""Wiqayah Heritage OS v9 — ICH + Consent + Twin Tiling (SQLModel)
"""

from __future__ import annotations

from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

from sqlmodel import SQLModel, Field, Column
from sqlalchemy.dialects.postgresql import JSONB, UUID, ARRAY
from geoalchemy2 import Geometry


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class ICHInventoryRecord(SQLModel, table=True):
    __tablename__ = "ich_inventory_records"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    ich_element_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    inventory_method: str = Field(nullable=False)
    community_participation: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))
    risks: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))
    safeguarding_needs: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))

    created_by: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class ICHCommunitySession(SQLModel, table=True):
    __tablename__ = "ich_community_sessions"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    community_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    ich_element_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    held_at: Optional[datetime] = Field(default=None)
    location: Optional[str] = Field(default=None, sa_column=Column(Geometry("POINT", srid=4326)))
    minutes_evidence_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    attendance: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))
    outcomes: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class ICHConsentMatrix(SQLModel, table=True):
    __tablename__ = "ich_consent_matrix"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    subject_type: str = Field(nullable=False, index=True)
    subject_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    allowed_uses: List[str] = Field(default_factory=list, sa_column=Column(ARRAY(str), nullable=False, server_default="{}"))
    restricted_uses: List[str] = Field(default_factory=list, sa_column=Column(ARRAY(str), nullable=False, server_default="{}"))
    expires_at: Optional[datetime] = Field(default=None)

    evidence_item_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class ICHTranscript(SQLModel, table=True):
    __tablename__ = "ich_transcripts"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    ich_element_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    evidence_item_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    language: Optional[str] = Field(default=None)
    dialect_hint: Optional[str] = Field(default=None)

    transcript_text: Optional[str] = Field(default=None)
    tokens_meta: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class ICHKnowledgeUnit(SQLModel, table=True):
    __tablename__ = "ich_knowledge_units"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    ich_element_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    unit_type: str = Field(nullable=False, index=True)
    value: str = Field(nullable=False, index=True)

    confidence: Optional[float] = Field(default=None)
    source_evidence_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class TwinTilingJob(SQLModel, table=True):
    __tablename__ = "twin_tiling_jobs"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    source_model_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    status: str = Field(default="queued", nullable=False, index=True)
    tiler: str = Field(default="custom", nullable=False)

    output_tileset_model_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    metrics: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class TwinTilesetMetadata(SQLModel, table=True):
    __tablename__ = "twin_tileset_metadata"
    id: uuid.UUID = Field(default_factory=_uuid, sa_column=Column(UUID(as_uuid=True), primary_key=True))
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    workspace_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))

    model_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))
    tileset_json_evidence_id: Optional[uuid.UUID] = Field(default=None, sa_column=Column(UUID(as_uuid=True), index=True))
    bounding_volume: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}"))
    geometric_error: Optional[float] = Field(default=None)
    content_types: List[str] = Field(default_factory=list, sa_column=Column(ARRAY(str), nullable=False, server_default="{}"))

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
