from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlmodel import Session, select
from typing import Dict, Any, Optional
import uuid
from datetime import datetime

from app.db import get_session
from app.security import require_role
from app.governance_v10 import audit_event
from app.models_ich_v9 import TwinTilingJob

router = APIRouter(prefix="/api/v1/twin", tags=["Twin Tiling v9"])

@router.post("/models/{model_id}/tiling")
def enqueue_tiling_job(
    request: Request,
    model_id: uuid.UUID,
    payload: Dict[str, Any],
    tenant_id: uuid.UUID = Query(...),
    workspace_id: Optional[uuid.UUID] = Query(None),
    session: Session = Depends(get_session),
):
    require_role('reviewer')(request, session)
    if not tenant_id:
        raise HTTPException(status_code=400, detail="tenant_id is required")

    tiler = payload.get("tiler", "custom")
    job = TwinTilingJob(
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        source_model_id=model_id,
        status="queued",
        tiler=tiler,
        metrics={"target_format": payload.get("target_format", "3dtiles_pnts"), "options": payload.get("options", {})},
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    audit_event(session, tenant_id, action='twin.tiling.enqueue', object_type='twin_tiling_job', object_id=job.id, meta={'source_model_id': str(model_id)})
    return {"job_id": str(job.id), "status": job.status}

@router.get("/tiling/jobs/{job_id}")
def get_tiling_job(request: Request, job_id: uuid.UUID, tenant_id: uuid.UUID = Query(...), session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    stmt = select(TwinTilingJob).where(TwinTilingJob.id == job_id, TwinTilingJob.tenant_id == tenant_id)
    job = session.exec(stmt).first()
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return job
