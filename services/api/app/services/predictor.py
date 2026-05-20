from __future__ import annotations
from typing import List, Dict, Any

def clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))

def ar1_forecast(series: List[float], steps: int = 24) -> List[float]:
    # Pure-python baseline AR(1) estimated via least squares (no heavy deps)
    if len(series) < 20:
        last = series[-1] if series else 0.0
        return [float(last)] * steps

    x = series[:-1]
    y = series[1:]
    mx = sum(x)/len(x); my = sum(y)/len(y)
    num = sum((xi-mx)*(yi-my) for xi,yi in zip(x,y))
    den = sum((xi-mx)**2 for xi in x) + 1e-9
    phi = num/den
    c = my - phi*mx

    # stabilize
    phi = max(-0.98, min(0.98, phi))

    out = []
    cur = float(series[-1])
    for _ in range(steps):
        cur = c + phi*cur
        out.append(float(cur))
    return out

def forecast_risk_from_components(components_series: Dict[str, List[float]], steps: int = 24) -> Dict[str, Any]:
    # Forecast final risk by forecasting dominant components then recombining weights
    weights = {"hygrothermal":0.35,"salt_cycles":0.18,"corrosion":0.22,"anomaly_vibration":0.10,"anomaly_rh_trend":0.08,"anomaly_temp_trend":0.07}
    keys = [k for k in weights.keys() if k in components_series and len(components_series[k]) >= 10]

    comp_fc: Dict[str, List[float]] = {}
    for k in keys:
        comp_fc[k] = [clamp01(v) for v in ar1_forecast([clamp01(x) for x in components_series[k]], steps=steps)]

    curve = []
    for i in range(steps):
        num = 0.0; den = 0.0
        for k,w in weights.items():
            if k in comp_fc:
                num += w*comp_fc[k][i]
                den += w
        risk = clamp01(num/den) if den > 0 else 0.0
        conf = clamp01(1.0 - (i/float(steps))*0.45)  # horizon decay
        curve.append({"h": i+1, "risk_score": risk, "confidence": conf})

    return {"model":"baseline_ar1","curve":curve, "components_forecast": comp_fc}
