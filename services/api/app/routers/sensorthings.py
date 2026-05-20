from __future__ import annotations
from fastapi import APIRouter, Depends, Request
from sqlmodel import Session, select
from ..db import get_session
from ..security import require_role
from ..models import IoTDevice, Asset, Observation

router = APIRouter()

# --- Minimal OData-like query options for SensorThings ---
def _apply_top(rows, request, default=1000, max_top=5000):
    top = request.query_params.get("$top")
    if not top:
        return rows[:default]
    try:
        n = int(top)
        n = max(0, min(n, max_top))
    except:
        n = default
    return rows[:n]

def _apply_orderby(rows, request, keymap: dict):
    ob = request.query_params.get("$orderby")
    if not ob:
        return rows
    parts = ob.split()
    field = parts[0].strip()
    direction = (parts[1].strip().lower() if len(parts)>1 else "asc")
    key = keymap.get(field)
    if not key:
        return rows
    rev = direction == "desc"
    try:
        return sorted(rows, key=lambda r: getattr(r, key), reverse=rev)
    except:
        return rows

def _apply_filter(rows, request, allowed_fields: dict):
    f = request.query_params.get("$filter")
    if not f:
        return rows
    import re
    m = re.match(r"^([A-Za-z0-9_\/\.]+)\s+(eq|ge|le)\s+'([^']*)'\s*$", f.strip())
    if not m:
        return rows
    field, op, val = m.group(1), m.group(2), m.group(3)
    attr = allowed_fields.get(field)
    if not attr:
        return rows

    def to_str(v):
        try:
            if hasattr(v, "isoformat"):
                return v.isoformat() + "Z"
        except:
            pass
        return str(v)

    def keep(r):
        v = getattr(r, attr, None)
        if v is None:
            return False
        vv = to_str(v)
        if op == "eq":
            return vv == val
        if op == "ge":
            return vv >= val
        if op == "le":
            return vv <= val
        return True

    return [r for r in rows if keep(r)]


def _thing(d: IoTDevice):
    return {
        "@iot.id": d.id,
        "name": d.name or d.device_id,
        "description": "Wiqayah IoT device",
        "properties": {"device_id": d.device_id, "last_seen": d.last_seen.isoformat()+"Z"},
    }

def _location(a: Asset):
    return {
        "@iot.id": a.id,
        "name": a.name_en,
        "description": a.name_ar,
        "encodingType": "application/vnd.geo+json",
        "location": {"type":"Point","coordinates":[a.lon, a.lat]},
        "properties": {"zone_id": a.zone_id, "material": a.material}
    }

@router.get("")
def index(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    return {
        "value": [
            {"name":"Things","url":"Things"},
            {"name":"Locations","url":"Locations"},
            {"name":"Datastreams","url":"Datastreams"},
            {"name":"Observations","url":"Observations"},
        ]
    }

@router.get("/Things")
def things(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    rows = session.exec(select(IoTDevice).limit(5000)).all()
    rows = _apply_filter(rows, request, {'device_id':'device_id','name':'name','last_seen':'last_seen'})
    rows = _apply_orderby(rows, request, {'last_seen':'last_seen','name':'name','device_id':'device_id'})
    rows = _apply_top(rows, request, default=1000, max_top=5000)
    return {"value":[_thing(d) for d in rows]}

@router.get("/Things({thing_id})")
def thing_one(request: Request, thing_id: str, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    d = session.get(IoTDevice, thing_id)
    if not d:
        return {"value":[]}
    return _thing(d)

@router.get("/Locations")
def locations(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    rows = session.exec(select(Asset).limit(5000)).all()
    rows = _apply_filter(rows, request, {'zone_id':'zone_id','material':'material','name_en':'name_en','name_ar':'name_ar'})
    rows = _apply_orderby(rows, request, {'name_en':'name_en','name_ar':'name_ar'})
    rows = _apply_top(rows, request, default=2000, max_top=5000)
    return {"value":[_location(a) for a in rows]}

@router.get("/Observations")
def observations(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    rows = session.exec(select(Observation).limit(20000)).all()
    rows = _apply_filter(rows, request, {'phenomenonTime':'ts','asset_id':'asset_id'})
    rows = _apply_orderby(rows, request, {'phenomenonTime':'ts'})
    rows = _apply_top(rows, request, default=5000, max_top=20000)
    return {"value":[
        {"@iot.id": o.id,
         "phenomenonTime": o.ts.isoformat()+"Z",
         "resultTime": o.ts.isoformat()+"Z",
         "result": {"temp_c": o.temp_c, "rh": o.rh, "vibration": o.vibration},
         "properties": {"asset_id": o.asset_id}
        } for o in rows
    ]}

@router.get("/Datastreams")
def datastreams(request: Request, session: Session = Depends(get_session)):
    require_role("viewer")(request, session)
    # Minimal: one datastream per device (if linked to an asset)
    rows = session.exec(select(IoTDevice).limit(5000)).all()
    rows = _apply_filter(rows, request, {'device_id':'device_id','asset_id':'asset_id'})
    rows = _apply_orderby(rows, request, {'device_id':'device_id','last_seen':'last_seen'})
    rows = _apply_top(rows, request, default=1000, max_top=5000)
    ds = []
    for d in rows:
        ds.append({
            "@iot.id": d.id,
            "name": f"Observations-{d.device_id}",
            "description": "Wiqayah observations stream",
            "properties": {"device_id": d.device_id, "asset_id": d.asset_id},
        })
    return {"value": ds}
