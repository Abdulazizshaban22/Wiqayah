from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
import os
import requests

OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_HISTORICAL = "https://archive-api.open-meteo.com/v1/archive"

@dataclass
class ExogSeries:
    timestamps: List[datetime]
    exog: List[List[float]]     # rows aligned with timestamps
    feature_names: List[str]

# Simple in-process cache to avoid repeated calls on same window
_CACHE: Dict[str, Tuple[float, Any]] = {}  # key -> (epoch, payload)
_TTL_SEC = 30 * 60

def _cache_get(key: str):
    now = datetime.now(timezone.utc).timestamp()
    item = _CACHE.get(key)
    if not item:
        return None
    ts, payload = item
    if now - ts > _TTL_SEC:
        _CACHE.pop(key, None)
        return None
    return payload

def _cache_set(key: str, payload: Any):
    _CACHE[key] = (datetime.now(timezone.utc).timestamp(), payload)

def _to_datestr(dt: datetime) -> str:
    return dt.date().isoformat()

def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def _request_json(url: str, params: Dict[str, Any], timeout: int = 12) -> Dict[str, Any]:
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()

def fetch_hourly(lat: float, lon: float, start: datetime, end: datetime,
                 variables: Optional[List[str]] = None) -> Dict[str, Any]:
    start = _ensure_utc(start)
    end = _ensure_utc(end)
    variables = variables or ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]
    key = f"hourly:{lat:.4f}:{lon:.4f}:{_to_datestr(start)}:{_to_datestr(end)}:{','.join(variables)}"
    cached = _cache_get(key)
    if cached:
        return cached

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": _to_datestr(start),
        "end_date": _to_datestr(end),
        "hourly": ",".join(variables),
        "timezone": "GMT"
    }
    # Use archive API for the past; forecast API works for near future as well
    # We'll decide based on end date relative to now
    now = datetime.now(timezone.utc)
    use_archive = end.date() <= now.date()
    url = OPEN_METEO_HISTORICAL if use_archive else OPEN_METEO_FORECAST
    payload = _request_json(url, params)
    _cache_set(key, payload)
    return payload

def build_exog_series(lat: float, lon: float, timestamps: List[datetime]) -> ExogSeries:
    if not timestamps:
        return ExogSeries(timestamps=[], exog=[], feature_names=[])

    ts_sorted = sorted([_ensure_utc(t) for t in timestamps])
    start = ts_sorted[0] - timedelta(hours=2)
    end = ts_sorted[-1] + timedelta(hours=2)

    payload = fetch_hourly(lat, lon, start, end)
    hourly = payload.get("hourly", {})
    tlist = hourly.get("time", [])
    if not tlist:
        return ExogSeries(timestamps=ts_sorted, exog=[[0.0,0.0,0.0,0.0] for _ in ts_sorted],
                          feature_names=["temp_c","rh","precip_mm","wind_mps"])

    # map time string -> row
    # Open-Meteo returns ISO strings like "2025-01-01T00:00"
    feature_names = ["temp_c","rh","precip_mm","wind_mps"]
    temp = hourly.get("temperature_2m", [])
    rh = hourly.get("relative_humidity_2m", [])
    pr = hourly.get("precipitation", [])
    wind = hourly.get("wind_speed_10m", [])
    idx = {tlist[i].replace("Z",""): i for i in range(len(tlist))}

    rows: List[List[float]] = []
    for t in ts_sorted:
        key = t.strftime("%Y-%m-%dT%H:00")
        i = idx.get(key)
        if i is None:
            rows.append([0.0,0.0,0.0,0.0])
        else:
            rows.append([
                float(temp[i]) if i < len(temp) and temp[i] is not None else 0.0,
                float(rh[i])/100.0 if i < len(rh) and rh[i] is not None else 0.0,   # normalize
                float(pr[i]) if i < len(pr) and pr[i] is not None else 0.0,
                float(wind[i]) if i < len(wind) and wind[i] is not None else 0.0
            ])
    return ExogSeries(timestamps=ts_sorted, exog=rows, feature_names=feature_names)

def build_future_exog(lat: float, lon: float, start: datetime, steps: int, freq_hours: int = 1) -> ExogSeries:
    start = _ensure_utc(start)
    future_ts = [start + timedelta(hours=freq_hours*(i+1)) for i in range(steps)]
    return build_exog_series(lat, lon, future_ts)
