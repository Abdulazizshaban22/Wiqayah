from __future__ import annotations
from fastapi import APIRouter, Depends, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
from sqlmodel import Session, select
from datetime import datetime
import os, hashlib
from ..db import get_session
from ..security import require_role
from ..models import PMTilesPack
from ..services.rangefile import read_range

router = APIRouter()

def storage_dir() -> str:
    d = os.getenv("STORAGE_DIR", "/data/uploads")
    os.makedirs(d, exist_ok=True)
    return d

def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

@router.get('/gis/packs')
def list_packs(request: Request, region_code: str|None=None, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    q = select(PMTilesPack).order_by(PMTilesPack.created_at.desc())
    if region_code:
        q = q.where(PMTilesPack.region_code==region_code)
    rows = session.exec(q.limit(500)).all()
    return {"packs":[{
        "id": r.id,
        "region_code": r.region_code,
        "version": r.version,
        "sha256": r.sha256,
        "size_bytes": r.size_bytes,
        "minzoom": r.minzoom,
        "maxzoom": r.maxzoom,
        "bounds": r.bounds_json,
        "is_active": r.is_active,
        "created_at": r.created_at.isoformat()+"Z",
    } for r in rows]}

@router.post('/gis/packs/upload')
def upload_pack(request: Request,
                file: UploadFile = File(...),
                region_code: str = Form('KSA'),
                version: str = Form('v1'),
                minzoom: int = Form(0),
                maxzoom: int = Form(14),
                bounds_json: str = Form('{}'),
                session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    if not file.filename.lower().endswith('.pmtiles'):
        raise HTTPException(400, 'expected .pmtiles')
    root = os.path.join(storage_dir(), 'pmtiles', region_code, version)
    os.makedirs(root, exist_ok=True)
    out_path = os.path.join(root, 'tiles.pmtiles')
    with open(out_path, 'wb') as f:
        while True:
            chunk = file.file.read(1024*1024)
            if not chunk:
                break
            f.write(chunk)
    sha = _sha256_file(out_path)
    size = os.stat(out_path).st_size

    pack = PMTilesPack(
        region_code=region_code,
        version=version,
        file_path=out_path,
        sha256=sha,
        size_bytes=size,
        minzoom=int(minzoom),
        maxzoom=int(maxzoom),
        bounds_json=bounds_json,
        is_active=False,
        created_at=datetime.utcnow(),
    )
    session.add(pack); session.commit(); session.refresh(pack)
    return {"id": pack.id, "sha256": sha, "size_bytes": size}

@router.post('/gis/packs/{pack_id}/activate')
def activate_pack(request: Request, pack_id: str, session: Session = Depends(get_session)):
    require_role('admin')(request, session)
    pack = session.get(PMTilesPack, pack_id)
    if not pack:
        raise HTTPException(404, 'pack not found')
    # deactivate others in same region
    others = session.exec(select(PMTilesPack).where(PMTilesPack.region_code==pack.region_code)).all()
    for o in others:
        o.is_active = (o.id == pack.id)
        session.add(o)
    session.commit()
    return {"ok": True, "active_id": pack.id}

@router.get('/gis/packs/active/{region_code}')
def get_active(request: Request, region_code: str, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    pack = session.exec(select(PMTilesPack).where(PMTilesPack.region_code==region_code, PMTilesPack.is_active==True).order_by(PMTilesPack.created_at.desc())).first()
    if not pack:
        return {"region_code": region_code, "active": None}
    return {"region_code": region_code, "active": {
        "id": pack.id,
        "version": pack.version,
        "sha256": pack.sha256,
        "url": f"/gis/pmtiles/{region_code}",
        "minzoom": pack.minzoom,
        "maxzoom": pack.maxzoom,
        "bounds": pack.bounds_json,
    }}

@router.get('/gis/pmtiles/{region_code}')
def serve_pmtiles(request: Request, region_code: str, version: str|None=None, session: Session = Depends(get_session)):
    require_role('viewer')(request, session)
    q = select(PMTilesPack).where(PMTilesPack.region_code==region_code)
    if version:
        q = q.where(PMTilesPack.version==version)
    else:
        q = q.where(PMTilesPack.is_active==True)
    pack = session.exec(q.order_by(PMTilesPack.created_at.desc())).first()
    if not pack or not pack.file_path or not os.path.exists(pack.file_path):
        raise HTTPException(404, 'pmtiles not available')

    rr = read_range(pack.file_path, request.headers.get('Range'))
    headers = dict(rr.headers)
    headers['Content-Type'] = 'application/octet-stream'
    # caching: safe for offline packs
    headers.setdefault('Cache-Control', 'public, max-age=31536000, immutable')
    return Response(content=rr.body, status_code=rr.status, headers=headers)
