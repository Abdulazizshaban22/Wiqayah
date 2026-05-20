from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List
import json

from sqlmodel import Session, select
from ..models import Zone, EnvTimeseries
from .weather_exog import fetch_hourly

def _dt_from_iso(s: str) -> datetime:
    # "2025-01-01T00:00" -> utc
    return datetime.strptime(s[:16], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)

def refresh_zone_env(session: Session, zone: Zone, days_back: int = 14, days_forward: int = 7) -> dict:
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days_back)
    end = now + timedelta(days=days_forward)

    center_lat = (float(zone.min_lat) + float(zone.max_lat)) / 2.0
    center_lon = (float(zone.min_lon) + float(zone.max_lon)) / 2.0
    payload = fetch_hourly(center_lat, center_lon, start, end)
    hourly = payload.get("hourly", {})
    tlist = hourly.get("time", [])
    temp = hourly.get("temperature_2m", [])
    rh = hourly.get("relative_humidity_2m", [])
    pr = hourly.get("precipitation", [])
    wind = hourly.get("wind_speed_10m", [])

    # Upsert by (zone_id, ts)
    inserted = 0
    updated = 0
    for i,ts in enumerate(tlist):
        dt = _dt_from_iso(ts)
        existing = session.exec(select(EnvTimeseries).where(EnvTimeseries.scope=="zone", EnvTimeseries.zone_id==zone.id, EnvTimeseries.ts==dt)).first()
        if not existing:
            e = EnvTimeseries(scope="zone", zone_id=zone.id, ts=dt,
                              temp_c=float(temp[i] or 0.0),
                              rh=float(rh[i] or 0.0)/100.0,
                              precip_mm=float(pr[i] or 0.0),
                              wind_mps=float(wind[i] or 0.0))
            session.add(e)
            inserted += 1
        else:
            existing.temp_c=float(temp[i] or 0.0)
            existing.rh=float(rh[i] or 0.0)/100.0
            existing.precip_mm=float(pr[i] or 0.0)
            existing.wind_mps=float(wind[i] or 0.0)
            updated += 1
    session.commit()
    return {"ok": True, "inserted": inserted, "updated": updated, "start": start.isoformat(), "end": end.isoformat()}
