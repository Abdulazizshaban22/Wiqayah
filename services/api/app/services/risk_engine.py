from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any
import math

@dataclass
class RiskResult:
    risk_score: float
    confidence: float
    severity: str
    taxonomy: str
    components: Dict[str, float]
    trace: Dict[str, Any]

def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))

def zscore_anomaly(values: List[float]) -> float:
    if len(values) < 12:
        return 0.0
    m = sum(values)/len(values)
    var = sum((v-m)**2 for v in values)/len(values)
    sd = math.sqrt(var) if var > 1e-9 else 0.0
    if sd == 0.0:
        return 0.0
    z = abs(values[-1]-m)/sd
    return clamp01(z/4.0)

def ewma_trend(values: List[float], alpha: float=0.2) -> float:
    if len(values) < 10:
        return 0.0
    s = values[0]
    for v in values[1:]:
        s = alpha*v + (1-alpha)*s
    dev = abs(values[-1] - s)
    denom = (sum(abs(v) for v in values)/len(values)) + 1e-6
    return clamp01((dev/denom) * 2.0)

def hygrothermal_risk(temp_c: float, rh: float) -> float:
    rh_part = clamp01((rh - 60.0)/30.0)
    t_part = clamp01((temp_c - 20.0)/20.0)
    return clamp01(0.65*rh_part + 0.35*t_part)

def salt_cycle_indicator(rh_series: List[float], threshold: float=75.0) -> float:
    if len(rh_series) < 24:
        return 0.0
    crossings = 0
    prev = rh_series[0] > threshold
    for r in rh_series[1:]:
        cur = r > threshold
        if cur != prev:
            crossings += 1
        prev = cur
    return clamp01(crossings / 12.0)

def corrosion_drf_estimator(temp_c: float, rh: float, pollution_index: float=0.0) -> float:
    rh_part = clamp01((rh - 50.0)/45.0)
    t_part = clamp01((temp_c)/40.0)
    p_part = clamp01(pollution_index)
    return clamp01(0.70*rh_part + 0.20*t_part + 0.10*p_part)

def taxonomy_from_components(comp: Dict[str,float]) -> str:
    if comp.get("corrosion",0) >= 0.7:
        return "material_corrosion"
    if comp.get("salt_cycles",0) >= 0.7:
        return "salt_crystallization"
    return "environmental"

def combine_scores(components: Dict[str, float], weights: Dict[str, float]) -> float:
    num = 0.0
    den = 0.0
    for k,v in components.items():
        w = weights.get(k, 0.0)
        num += w*v
        den += w
    return clamp01(num/den) if den > 0 else 0.0

def compute_risk(observations: List[Dict[str, Any]], calibration: dict | None = None) -> RiskResult:
    if not observations:
        return RiskResult(0.0, 0.0, "info", "unknown", {}, {"reason":"no_observations"})
    last = observations[-1]
    temp_c = float(last.get("temp_c", 0.0)); rh = float(last.get("rh", 0.0))
    vib = [float(o.get("vibration", 0.0)) for o in observations[-144:]]
    rhs = [float(o.get("rh", 0.0)) for o in observations[-480:]]
    temps = [float(o.get("temp_c", 0.0)) for o in observations[-480:]]

    comp = {
        "hygrothermal": hygrothermal_risk(temp_c, rh),
        "salt_cycles": salt_cycle_indicator(rhs),
        "corrosion": corrosion_drf_estimator(temp_c, rh),
        "anomaly_vibration": zscore_anomaly(vib),
        "anomaly_rh_trend": ewma_trend(rhs),
        "anomaly_temp_trend": ewma_trend(temps),
    }
    weights = {"hygrothermal":0.35,"salt_cycles":0.18,"corrosion":0.22,"anomaly_vibration":0.10,"anomaly_rh_trend":0.08,"anomaly_temp_trend":0.07}

    # weights can be calibrated per zone/material/global via CalibrationProfile
    weights = apply_calibration_weights(weights, calibration)
    score = combine_scores(comp, weights)

    n = len(observations)
    confidence = clamp01(math.log1p(n)/math.log1p(300))

    if score >= 0.85: sev="critical"
    elif score >= 0.65: sev="warning"
    else: sev="info"

    tax = taxonomy_from_components(comp)
    trace = {"weights":weights,"components":comp,"score":score,"confidence":confidence,"severity":sev,"taxonomy":tax}
    return RiskResult(score, confidence, sev, tax, comp, trace)


def apply_calibration_weights(default_weights: dict, calibration: dict | None) -> dict:
    if not calibration:
        return default_weights
    try:
        w = calibration.get("weights") or {}
        out = dict(default_weights)
        # allow partial override
        for k,v in w.items():
            if k in out:
                out[k] = float(v)
        # renormalize
        s = sum(max(0.0,float(v)) for v in out.values()) + 1e-9
        for k in out.keys():
            out[k] = max(0.0,float(out[k]))/s
        return out
    except Exception:
        return default_weights
