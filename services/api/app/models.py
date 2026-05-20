from __future__ import annotations
from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
import uuid

def _uuid() -> str:
    return str(uuid.uuid4())

class Zone(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name_ar: str
    name_en: str
    region_code: str = Field(default="KSA")
    min_lat: float = 0.0
    min_lon: float = 0.0
    max_lat: float = 0.0
    max_lon: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Asset(SQLModel, table=True):
    elevation_m: float | None = Field(default=None)
    soil_class: str | None = Field(default=None, index=True)
    coast_km: float | None = Field(default=None)

    id: str = Field(default_factory=_uuid, primary_key=True)
    zone_id: str = Field(foreign_key="zone.id", index=True)
    name_ar: str
    name_en: str
    material: str = Field(default="stone")
    lat: float = 0.0
    lon: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Observation(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(foreign_key="asset.id", index=True)
    ts: datetime = Field(default_factory=datetime.utcnow, index=True)
    temp_c: float
    rh: float
    vibration: float = 0.0

class Alert(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(foreign_key="asset.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    taxonomy: str = Field(default="environmental")
    severity: str = Field(default="warning")
    risk_score: float
    confidence: float
    title_ar: str
    title_en: str
    status: str = Field(default="open")
    decision_trace_json: str = Field(default="{}")
    acknowledged_at: Optional[datetime] = None

class Case(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(foreign_key="asset.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    status: str = Field(default="new")
    severity: str = Field(default="warning", index=True)
    title_ar: str = Field(default="")
    title_en: str = Field(default="")
    source_alert_id: Optional[str] = Field(default=None, index=True)
    assigned_to: Optional[str] = Field(default=None, index=True)
    summary_ar: str = Field(default="")
    summary_en: str = Field(default="")
    meta_json: str = Field(default="{}")


class CaseAttachment(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    case_id: str = Field(foreign_key="case.id", index=True)
    uploaded_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    uploader: str = Field(default="")
    filename: str
    content_type: str = Field(default="application/octet-stream")
    storage_path: str
    note: str = Field(default="")

class Task(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    type: str = Field(default="survey")
    priority: str = Field(default="medium")
    status: str = Field(default="open")
    asset_id: Optional[str] = Field(default=None, index=True)
    case_id: Optional[str] = Field(default=None, index=True)
    title_ar: str = Field(default="مهمة ميدانية")
    title_en: str = Field(default="Field task")
    details_ar: str = Field(default="")
    details_en: str = Field(default="")
    assigned_to: Optional[str] = Field(default=None, index=True)

class Notification(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    user_id: Optional[str] = Field(default=None, index=True)
    level: str = Field(default="info")
    title_ar: str = Field(default="")
    title_en: str = Field(default="")
    body_ar: str = Field(default="")
    body_en: str = Field(default="")
    read_at: Optional[datetime] = None


class HeritageSite(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name_ar: str
    name_en: str
    country_code: str = Field(default="SA")
    # UNESCO/ICOMOS core concepts: OUV + attributes + threats + monitoring
    ouv_summary_ar: str = Field(default="")
    ouv_summary_en: str = Field(default="")
    attributes_json: str = Field(default="{}")  # key attributes supporting OUV
    threats_json: str = Field(default="{}")     # current/potential threats
    monitoring_plan_json: str = Field(default="{}")  # indicators + frequency + responsibilities
    zone_id: str | None = Field(default=None, index=True)  # optional link to Zone
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RiskForecast(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(foreign_key="asset.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    horizon_hours: int = Field(default=24)
    # store a small forecast curve as json: [{h, risk_score, confidence}, ...]
    forecast_json: str = Field(default="[]")
    model: str = Field(default="baseline_ar1")



class CalibrationProfile(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    scope_type: str = Field(default="global", index=True)  # global | zone | material
    scope_id: str = Field(default="*", index=True)         # '*' for global, or zone_id/material
    weights_json: str = Field(default="{}")                # {"hygrothermal":0.35,...}
    note: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

class ModelRun(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(foreign_key="asset.id", index=True)
    model: str = Field(default="sarimax")
    params_json: str = Field(default="{}")
    metrics_json: str = Field(default="{}")  # {"rmse":..., "mae":..., "mape":...}
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class SettingsKV(SQLModel, table=True):
    key: str = Field(primary_key=True)
    value_json: str = Field(default="{}")
    updated_at: datetime = Field(default_factory=datetime.utcnow, index=True)

class ModelAlert(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    scope: str = Field(default="global", index=True)  # global|asset
    asset_id: str | None = Field(default=None, index=True)
    kind: str = Field(default="drift", index=True)    # drift|promotion|degradation
    message: str = Field(default="")
    meta_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class EnvTimeseries(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    scope: str = Field(default="zone", index=True)  # zone|asset
    zone_id: str | None = Field(default=None, index=True)
    asset_id: str | None = Field(default=None, index=True)
    ts: datetime = Field(index=True)
    temp_c: float = Field(default=0.0)
    rh: float = Field(default=0.0)          # 0..1
    precip_mm: float = Field(default=0.0)
    wind_mps: float = Field(default=0.0)
    source: str = Field(default="open-meteo")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

class FieldVisit(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(index=True)
    user: str = Field(default="", index=True)
    ts_client: datetime = Field(index=True)
    ts_server: datetime = Field(default_factory=datetime.utcnow, index=True)
    lat: float = Field(default=0.0)
    lon: float = Field(default=0.0)
    accuracy_m: float = Field(default=0.0)
    status: str = Field(default="submitted", index=True)  # submitted|verified
    severity_hint: float = Field(default=0.0)             # 0..1
    notes: str = Field(default="")
    media_json: str = Field(default="[]")                 # [{name,content_type,size,sha256}]
    proof_json: str = Field(default="{}")                 # {gps_time, device, nonce, hash}


class IoTDevice(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    device_id: str = Field(index=True, unique=True)
    name: str = Field(default="")
    asset_id: str | None = Field(default=None, index=True)
    last_seen: datetime = Field(default_factory=datetime.utcnow, index=True)
    meta_json: str = Field(default="{}")


class MonitoringReport(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    report_type: str = Field(index=True)  # periodic | soc | reactive
    site_name: str = Field(default="", index=True)
    site_code: str = Field(default="", index=True)
    period_start: str = Field(default="")
    period_end: str = Field(default="")
    status: str = Field(default="draft", index=True)  # draft|submitted|archived
    content_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)



class DecisionMatrix(SQLModel, table=True):
    """Sector × Criteria × Options decision matrix for heritage + urban planning decisions."""
    id: str = Field(default_factory=_uuid, primary_key=True)
    site_id: str | None = Field(default=None, index=True)
    title: str = Field(default="", index=True)
    status: str = Field(default="draft", index=True)  # draft|submitted|approved|archived
    sectors_json: str = Field(default="[]")           # list[{id,name,weight}]
    criteria_json: str = Field(default="[]")          # list[{id,name,weight,scale}]
    options_json: str = Field(default="[]")           # list[{id,label,impacts{sector{criterion:score}}}]
    results_json: str = Field(default="{}")           # computed scores + breakdown
    created_by: str = Field(default="", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class Decision(SQLModel, table=True):
    """A concrete decision derived from a DecisionMatrix."""
    id: str = Field(default_factory=_uuid, primary_key=True)
    matrix_id: str | None = Field(default=None, index=True)
    site_id: str | None = Field(default=None, index=True)
    selected_option_id: str = Field(default="")
    rationale: str = Field(default="")
    status: str = Field(default="draft", index=True)  # draft|submitted|approved|archived
    created_by: str = Field(default="", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class DecisionTrace(SQLModel, table=True):
    """Immutable audit/trace events for matrices and decisions (Decision Trace)."""
    id: str = Field(default_factory=_uuid, primary_key=True)
    ref_type: str = Field(index=True)     # matrix|decision
    ref_id: str = Field(index=True)
    event_type: str = Field(index=True)   # create|score|comment|approve|evidence|...
    actor: str = Field(default="", index=True)
    payload_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class EvidencePack(SQLModel, table=True):
    """Unified Evidence Pack record for reports/decisions/interventions."""
    id: str = Field(default_factory=_uuid, primary_key=True)
    kind: str = Field(index=True)        # report|decision|intervention
    ref_type: str = Field(index=True)    # report|matrix|decision|case|asset|site
    ref_id: str = Field(index=True)
    sha256: str = Field(default="", index=True)
    json_path: str = Field(default="")
    pdf_path: str = Field(default="")
    meta_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)



class WorkOrder(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    asset_id: str = Field(index=True)
    title: str = Field(default="")
    description: str = Field(default="")
    meta_json: str = Field(default="{}")
    priority: str = Field(default="medium", index=True)  # low|medium|high|critical
    status: str = Field(default="open", index=True)      # open|assigned|in_progress|done|closed|cancelled
    sla_hours: int = Field(default=72)
    due_at: datetime | None = Field(default=None, index=True)
    contractor_name: str = Field(default="", index=True)
    cost_code: str = Field(default="", index=True)
    estimated_cost: float = Field(default=0.0)
    actual_cost: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow, index=True)


# ---- Offline GIS Packs (PMTiles) ----
class PMTilesPack(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    region_code: str = Field(default="KSA", index=True)
    version: str = Field(default="v1", index=True)
    file_path: str = Field(default="")
    sha256: str = Field(default="")
    size_bytes: int = Field(default=0)
    minzoom: int = Field(default=0)
    maxzoom: int = Field(default=14)
    bounds_json: str = Field(default="{}")  # {minLon,minLat,maxLon,maxLat}
    is_active: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


# ---- Ops OS Extensions ----
class Material(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    sku: str = Field(default="", index=True)
    name_ar: str = Field(default="")
    name_en: str = Field(default="")
    unit: str = Field(default="unit")
    unit_cost: float = Field(default=0.0)
    meta_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class InventoryItem(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    location: str = Field(default="main", index=True)
    material_id: str = Field(index=True)
    qty_on_hand: float = Field(default=0.0)
    reorder_point: float = Field(default=0.0)
    reorder_qty: float = Field(default=0.0)
    updated_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class WorkOrderMaterial(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    workorder_id: str = Field(index=True)
    material_id: str = Field(index=True)
    qty: float = Field(default=0.0)
    unit_cost: float = Field(default=0.0)


class JobPlan(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    code: str = Field(default="", index=True)
    title_ar: str = Field(default="")
    title_en: str = Field(default="")
    steps_json: str = Field(default="[]")  # [{step, role, checklist, est_hours}]
    default_sla_hours: int = Field(default=72)
    default_materials_json: str = Field(default="[]")  # [{material_sku, qty}]
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class SLACalendar(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name: str = Field(default="Default", index=True)
    tz: str = Field(default="Asia/Riyadh")
    workdays_json: str = Field(default='{"sun":true,"mon":true,"tue":true,"wed":true,"thu":true,"fri":false,"sat":false}')
    hours_json: str = Field(default='{"start":"08:00","end":"16:00"}')
    holidays_json: str = Field(default="[]")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class EscalationRule(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name: str = Field(default="", index=True)
    applies_to_priority: str = Field(default="*")
    trigger_pct: float = Field(default=0.8)  # 0.8 means 80% of SLA consumed
    action_json: str = Field(default='{"notify_roles":["admin"],"set_priority":"high"}')
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class ContractorProfile(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name: str = Field(default="", index=True)
    contact_json: str = Field(default="{}")
    portal_enabled: bool = Field(default=True, index=True)
    kpis_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class ContractorScorecard(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    contractor_id: str = Field(index=True)
    period: str = Field(default="", index=True)  # YYYY-MM
    metrics_json: str = Field(default="{}")
    rating: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


# ---- Heritage Governance Extensions ----
class HeritageImpactAssessment(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    site_code: str = Field(default="", index=True)
    site_name: str = Field(default="", index=True)
    project_name: str = Field(default="")
    status: str = Field(default="draft", index=True)  # draft|submitted|approved|rejected
    content_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class DisasterDrill(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    site_code: str = Field(default="", index=True)
    name: str = Field(default="", index=True)
    scenario: str = Field(default="")
    playbook_json: str = Field(default="{}")
    schedule_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class DrillRun(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    drill_id: str = Field(index=True)
    started_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    ended_at: datetime | None = Field(default=None, index=True)
    outcomes_json: str = Field(default="{}")
    lessons_json: str = Field(default="[]")
