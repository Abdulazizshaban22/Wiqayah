import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app.db import get_session
from app.security import require_role
from app.models_ai_v1 import AIInference
from app.settings import settings

router = APIRouter(tags=["ai"])


def _material_vulnerability(material: str) -> float:
    m = (material or "").strip().lower()
    # قيم ابتدائية قابلة للمعايرة حسب الأدبيات المحلية ونتائج المختبر
    # 0 = مقاومة أعلى، 1 = هشاشة أعلى
    table = {
        "stone": 0.35,
        "limestone": 0.45,
        "sandstone": 0.55,
        "mudbrick": 0.75,
        "adobe": 0.75,
        "timber": 0.60,
        "wood": 0.60,
        "metal": 0.30,
        "mixed": 0.50,
        "unknown": 0.50,
        "": 0.50,
    }
    return float(table.get(m, 0.50))


def _clamp01(x: float) -> float:
    try:
        v = float(x)
    except Exception:
        v = 0.0
    if v < 0:
        return 0.0
    if v > 1:
        return 1.0
    return v


@router.post("/ai/v1/risk/heritage-integrity-index")
def heritage_integrity_index(request: Request, payload: Dict[str, Any], session: Session = Depends(get_session)):
    """مؤشر سلامة تراثي موحّد متعدد المصادر.

    الهدف: تحويل تعدد القياسات إلى رقم واحد قابل للمقارنة عبر المواقع
    مع سجل قرار يشرح لماذا خرجت النتيجة.

    المدخلات المتوقعة:
    - object_type: asset | heritage_site | zone
    - object_id: UUID
    - sensor_risk: 0..1
    - hazard_exposure: 0..1 (مناخ، رطوبة، فيضانات، زحف عمراني، ...)
    - material: نص
    - significance: 0..1 (قيمة تراثية/رمزية/تصنيف)
    - purpose: نص
    """

    u = require_role("viewer")(request, session)

    object_type = str(payload.get("object_type") or "asset")
    object_id_raw = payload.get("object_id")
    if not object_id_raw:
        raise HTTPException(400, "object_id required")
    try:
        object_id = uuid.UUID(str(object_id_raw))
    except Exception:
        raise HTTPException(400, "object_id must be a UUID")

    sensor_risk = _clamp01(payload.get("sensor_risk", 0.0))
    hazard_exposure = _clamp01(payload.get("hazard_exposure", 0.0))
    significance = _clamp01(payload.get("significance", 0.5))
    material = str(payload.get("material") or "unknown")
    purpose = str(payload.get("purpose") or "monitoring")

    vulnerability = _material_vulnerability(material)

    # خلط ذكي: المخاطر = مصادر + قابلية للتأثر + حساسية (القيمة التراثية)
    # 1) خطر أساسي من البيانات
    base_risk = (0.6 * sensor_risk) + (0.4 * hazard_exposure)
    # 2) تضخيم وفق هشاشة المادة
    material_factor = 0.7 + 0.6 * vulnerability
    # 3) رفع الحساسية وفق الأهمية (الأثر المتوقّع من الضرر)
    significance_factor = 0.85 + 0.5 * significance

    risk = _clamp01(base_risk * material_factor * significance_factor)

    # تحويله إلى مؤشر سلامة 0..100 (كلما زاد كان أفضل)
    integrity = float(round((1.0 - risk) * 100.0, 2))

    severity = (
        "low" if risk < 0.25 else
        "medium" if risk < 0.55 else
        "high" if risk < 0.80 else
        "critical"
    )

    recommended_actions = []
    if severity in ("high", "critical"):
        recommended_actions.extend([
            "إطلاق فحص ميداني خلال 72 ساعة",
            "تفعيل مراقبة أكثر كثافة للأصل أو المنطقة",
            "مراجعة خطة التهوية والعزل والرطوبة إن كانت ضمن المبنى",
        ])
    elif severity == "medium":
        recommended_actions.extend([
            "فحص ميداني خلال 14 يوم",
            "رفع تكرار أخذ القياسات أو تغطية المنطقة بمستشعر إضافي عند الحاجة",
        ])
    else:
        recommended_actions.extend([
            "استمرار المراقبة الدورية",
            "حفظ خط أساس للقياسات والصور للمقارنة الزمنية",
        ])

    trace = {
        "sensor_risk": sensor_risk,
        "hazard_exposure": hazard_exposure,
        "material": material,
        "vulnerability": vulnerability,
        "significance": significance,
        "base_risk": base_risk,
        "material_factor": material_factor,
        "significance_factor": significance_factor,
        "risk": risk,
        "integrity": integrity,
        "severity": severity,
    }

    # تخزين سجل الاستدلال مع المصدرية: هنا نضع بصمة بسيطة قابلة للتطوير
    inf = AIInference(
        tenant_id=settings.default_tenant_uuid,
        object_type=object_type,
        object_id=object_id,
        purpose=purpose,
        model_family="risk",
        model_version="heritage-integrity-index-v1",
        confidence=float(round(0.65 + 0.30 * (1.0 - abs(sensor_risk - hazard_exposure)), 3)),
        uncertainty=float(round(0.35 - 0.20 * (1.0 - abs(sensor_risk - hazard_exposure)), 3)),
        inputs_json={
            "sensor_risk": sensor_risk,
            "hazard_exposure": hazard_exposure,
            "material": material,
            "significance": significance,
        },
        outputs_json={
            "risk": risk,
            "integrity": integrity,
            "severity": severity,
            "recommended_actions": recommended_actions,
        },
        provenance_json={
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "generated_by": u.username,
            "pipeline": ["api.ai.v1.integrity"],
        },
        policy_json={
            "purpose": purpose,
            "role": "viewer",
        },
    )
    session.add(inf)
    session.commit()
    session.refresh(inf)

    return {
        "object_type": object_type,
        "object_id": str(object_id),
        "integrity_index": integrity,
        "risk": risk,
        "severity": severity,
        "recommended_actions": recommended_actions,
        "trace": trace,
        "inference_id": str(inf.id),
    }


@router.get("/ai/v1/inferences")
def list_inferences(request: Request, object_type: Optional[str] = None, object_id: Optional[str] = None, limit: int = 50, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    limit = max(1, min(int(limit or 50), 200))

    q = select(AIInference).where(AIInference.tenant_id == settings.default_tenant_uuid)
    if object_type:
        q = q.where(AIInference.object_type == object_type)
    if object_id:
        try:
            oid = uuid.UUID(str(object_id))
            q = q.where(AIInference.object_id == oid)
        except Exception:
            raise HTTPException(400, "object_id must be UUID")

    q = q.order_by(AIInference.created_at.desc()).limit(limit)
    rows = session.exec(q).all()

    out = []
    for r in rows:
        out.append({
            "id": str(r.id),
            "created_at": r.created_at.isoformat() + "Z",
            "object_type": r.object_type,
            "object_id": str(r.object_id),
            "purpose": r.purpose,
            "model_family": r.model_family,
            "model_version": r.model_version,
            "confidence": float(r.confidence or 0.0),
            "uncertainty": float(r.uncertainty or 0.0),
            "outputs": (r.outputs_json or {}),
            "trace": (r.provenance_json or {}),
        })
    return {"items": out, "count": len(out)}
