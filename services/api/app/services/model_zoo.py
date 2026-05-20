from __future__ import annotations
from typing import Dict, Any, List, Optional, Tuple
import math

from .predictor import ar1_forecast, clamp01
from .predictor import forecast_risk_from_components

def _safe_metrics(y_true: List[float], y_pred: List[float]) -> Dict[str, float]:
    n = min(len(y_true), len(y_pred))
    if n == 0:
        return {}
    yt = y_true[-n:]
    yp = y_pred[-n:]
    err = [yt[i]-yp[i] for i in range(n)]
    mae = sum(abs(e) for e in err)/n
    rmse = math.sqrt(sum(e*e for e in err)/n)
    mape = sum(abs(err[i]) / (abs(yt[i]) + 1e-9) for i in range(n))/n
    return {"mae": float(mae), "rmse": float(rmse), "mape": float(mape)}

def sarimax_forecast(series: List[float], steps: int = 24,
                    order: Tuple[int,int,int] = (1,0,1),
                    seasonal_order: Tuple[int,int,int,int] = (1,0,0,24),
                    exog: Optional[List[List[float]]] = None, exog_future: Optional[List[List[float]]] = None) -> Dict[str, Any]:
    """SARIMAX baseline with graceful fallback.
    - If statsmodels is not installed, falls back to AR(1).
    - Returns curve + confidence and basic fit metrics.
    """
    if len(series) < 30:
        fc = ar1_forecast(series, steps=steps)
        curve = [{"h": i+1, "risk_score": clamp01(fc[i]), "confidence": clamp01(0.75 - (i/steps)*0.25)} for i in range(steps)]
        return {"model":"fallback_ar1", "curve": curve, "metrics": {}}

    try:
        from statsmodels.tsa.statespace.sarimax import SARIMAX
    except Exception:
        fc = ar1_forecast(series, steps=steps)
        curve = [{"h": i+1, "risk_score": clamp01(fc[i]), "confidence": clamp01(0.75 - (i/steps)*0.25)} for i in range(steps)]
        return {"model":"fallback_ar1", "curve": curve, "metrics": {}}

    y = [float(x) for x in series]
    # small holdout for metrics
    hold = max(8, min(24, len(y)//10))
    train = y[:-hold]
    test = y[-hold:]

    model = SARIMAX(train, order=order, seasonal_order=seasonal_order, exog=exog[:-hold] if exog else None,
                    enforce_stationarity=False, enforce_invertibility=False)
    res = model.fit(disp=False)
    pred = res.get_forecast(steps=hold, exog=exog[-hold:] if exog else None)
    yhat = list(pred.predicted_mean)
    metrics = _safe_metrics(test, yhat)

    fc = res.get_forecast(steps=steps, exog=exog_future if exog_future is not None else None)
    mean = list(fc.predicted_mean)
    # approximate uncertainty: use standard error if available
    try:
        se = list(fc.se_mean)
    except Exception:
        se = [0.15]*len(mean)

    curve = []
    for i in range(steps):
        risk = clamp01(mean[i])
        # confidence decreases with uncertainty and horizon
        u = float(se[i])
        conf = clamp01(1.0 - min(0.9, (u*2.0)) - (i/steps)*0.25)
        curve.append({"h": i+1, "risk_score": risk, "confidence": conf})
    return {"model":"sarimax", "curve": curve, "metrics": metrics, "params": {"order": order, "seasonal_order": seasonal_order}}

def model_zoo_forecast(components_series: Dict[str, List[float]],
                       steps: int = 24,
                       preferred: str = "sarimax",
                       exog_series: Optional[List[List[float]]] = None,
                       exog_future: Optional[List[List[float]]] = None) -> Dict[str, Any]:
    """Forecast risk from components using a small model zoo.
    v1:
      - SARIMAX (primary) on the combined risk series
      - Fallback AR(1)
    """
    # build combined risk series (weighted avg) for training
    weights = {"hygrothermal":0.35,"salt_cycles":0.18,"corrosion":0.22,"anomaly_vibration":0.10,"anomaly_rh_trend":0.08,"anomaly_temp_trend":0.07}
    keys = [k for k in weights.keys() if k in components_series and len(components_series[k]) > 0]
    n = min(len(components_series[k]) for k in keys) if keys else 0
    combined = []
    for i in range(n):
        num = 0.0; den = 0.0
        for k,w in weights.items():
            if k in components_series:
                num += w*clamp01(components_series[k][i])
                den += w
        combined.append(clamp01(num/den) if den else 0.0)

    if preferred == "lstm":
        out = lstm_forecast(combined, steps=steps)
        out["source"] = "combined_components"
        return out

    if preferred == "sarimax":
        out = sarimax_forecast(combined, steps=steps, exog=exog_series, exog_future=exog_future)
        out["source"] = "combined_components"
        return out

    # fallback: forecast components then recombine
    return forecast_risk_from_components(components_series, steps=steps)


def lstm_forecast(series: List[float], steps: int = 24) -> Dict[str, Any]:
    """Optional LSTM forecasting plugin (feature-flagged).
    - ENABLE_LSTM=1 to attempt usage
    - No hard torch dependency: returns gracefully if unavailable.
    Note: this is a safe stub; integrate trained weights for real predictions.
    """
    import os
    if os.getenv("ENABLE_LSTM","0") != "1":
        return {"model":"lstm_not_enabled", "curve": [], "metrics": {}, "note":"Set ENABLE_LSTM=1 and install torch to enable."}
    try:
        import torch  # noqa: F401
    except Exception:
        return {"model":"lstm_unavailable", "curve": [], "metrics": {}, "note":"torch not installed."}

    last = float(series[-1]) if series else 0.0
    curve = [{"h": i+1, "risk_score": clamp01(last), "confidence": clamp01(0.65 - (i/steps)*0.25)} for i in range(steps)]
    return {"model":"lstm_stub", "curve": curve, "metrics": {}, "note":"Stub only. Provide trained weights for real predictions."}
