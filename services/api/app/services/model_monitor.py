from __future__ import annotations
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

DEFAULT_THRESHOLDS = {
    "champion_rmse_max": 0.25,
    "challenger_improve_rmse": 0.03,
    "min_runs": 5,
    "lookback_days": 14
}

def merge_thresholds(custom: dict | None) -> dict:
    out = dict(DEFAULT_THRESHOLDS)
    if custom:
        for k,v in custom.items():
            try:
                out[k] = float(v) if k != "min_runs" and k != "lookback_days" else int(v)
            except Exception:
                pass
    return out

def should_promote(champion: dict, challenger: dict, thresholds: dict) -> bool:
    # Promote if challenger rmse beats champion by a margin
    c_rmse = float(champion.get("rmse", 1e9))
    n_rmse = float(challenger.get("rmse", 1e9))
    return (c_rmse - n_rmse) >= float(thresholds["challenger_improve_rmse"])

def should_alert(champion: dict, thresholds: dict) -> bool:
    return float(champion.get("rmse", 0.0)) > float(thresholds["champion_rmse_max"])
