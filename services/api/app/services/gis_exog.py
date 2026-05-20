from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional, Tuple
import math
import json

from sqlmodel import Session, select
from ..models import Asset, Zone, EnvTimeseries

FEATURE_NAMES = ["temp_c","rh","precip_mm","wind_mps","coast_km","elevation_m","soil_sand","soil_clay","soil_silt","soil_unknown"]

def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def soil_onehot(soil_class: str | None) -> List[float]:
    # minimal controlled vocab; extend later
    s = (soil_class or "").lower()
    sand = 1.0 if "sand" in s else 0.0
    clay = 1.0 if "clay" in s else 0.0
    silt = 1.0 if "silt" in s else 0.0
    unk = 1.0 if (sand+clay+silt)==0.0 else 0.0
    return [sand, clay, silt, unk]

def get_zone_env_series(session: Session, zone_id: str, start: datetime, end: datetime) -> List[EnvTimeseries]:
    q = select(EnvTimeseries).where(EnvTimeseries.scope=="zone", EnvTimeseries.zone_id==zone_id, EnvTimeseries.ts>=start, EnvTimeseries.ts<=end).order_by(EnvTimeseries.ts.asc())
    return session.exec(q).all()

def build_exog_for_asset(session: Session, asset: Asset, timestamps: List[datetime]) -> tuple[List[List[float]], List[str]]:
    if not timestamps:
        return [], FEATURE_NAMES
    ts = sorted([_ensure_utc(t) for t in timestamps])
    start = ts[0] - timedelta(hours=2)
    end = ts[-1] + timedelta(hours=2)

    # Static covariates
    coast = float(asset.coast_km) if asset.coast_km is not None else 0.0
    elev = float(asset.elevation_m) if asset.elevation_m is not None else 0.0
    soil = soil_onehot(asset.soil_class)

    # Prefer zone stream if exists, else none (weather_exog will fill upstream)
    env_rows: Dict[str, EnvTimeseries] = {}
    if asset.zone_id:
        rows = get_zone_env_series(session, asset.zone_id, start, end)
        for r in rows:
            env_rows[_ensure_utc(r.ts).strftime("%Y-%m-%dT%H:00")] = r

    exog: List[List[float]] = []
    for t in ts:
        key = t.strftime("%Y-%m-%dT%H:00")
        r = env_rows.get(key)
        if r:
            base = [float(r.temp_c), float(r.rh), float(r.precip_mm), float(r.wind_mps)]
        else:
            base = [0.0,0.0,0.0,0.0]
        exog.append(base + [coast, elev] + soil)
    return exog, FEATURE_NAMES

def build_future_exog_for_asset(session: Session, asset: Asset, start: datetime, steps: int, freq_hours: int = 1) -> tuple[List[List[float]], List[str]]:
    start = _ensure_utc(start)
    future_ts = [start + timedelta(hours=freq_hours*(i+1)) for i in range(steps)]
    return build_exog_for_asset(session, asset, future_ts)
