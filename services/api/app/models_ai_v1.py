import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, SQLModel


class AIInference(SQLModel, table=True):
    """سجل موحّد لنتائج الذكاء الاصطناعي مع المصدرية والحوكمة.

    الفكرة: أي نتيجة ينتجها محرك الذكاء الاصطناعي يجب أن تُحفظ مع:
    - على أي كائن أثري أو سجل تراثي أُطلقت
    - لأي غرض استخدام
    - أي نموذج وإصدار
    - ما هي المدخلات والمخرجات
    - ما هي الثقة وعدم اليقين
    - ما هي المصدرية والسياسة

    هذا يحمي المنصة من الهلوسة، ويجعل النتائج قابلة للتدقيق، ويُسهّل بناء
    حزم الأدلة وملفات القرار.
    """

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    # Multi-tenant جاهز، لكن المنصة حالياً تستخدم tenant افتراضي في الإعدادات
    tenant_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    object_type: str = Field(index=True)  # asset | zone | heritage_site | ich | document | ...
    object_id: uuid.UUID = Field(sa_column=Column(UUID(as_uuid=True), nullable=False, index=True))

    purpose: str = Field(index=True)  # monitoring | conservation | research | public_story | training

    model_family: str = Field(index=True)   # risk | damage | change | transcription | knowledge
    model_version: str = Field(default="v1", index=True)

    confidence: float = Field(default=0.0)
    uncertainty: float = Field(default=0.0)

    inputs_json: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSONB, nullable=True))
    outputs_json: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSONB, nullable=True))

    # source provenance: references, sensor ids, imagery ids, timestamps, processing chain
    provenance_json: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSONB, nullable=True))

    # policy and governance snapshot used at inference time
    policy_json: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSONB, nullable=True))
