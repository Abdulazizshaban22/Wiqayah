from __future__ import annotations
from typing import Dict, Any
import math

def gaussian_fuse(prior_mean: float, prior_var: float, meas_mean: float, meas_var: float) -> Dict[str, Any]:
    """Bayesian fusion for two Gaussian estimates (Kalman update form).
    posterior_var = 1 / (1/prior_var + 1/meas_var)
    posterior_mean = posterior_var * (prior_mean/prior_var + meas_mean/meas_var)
    """
    pv = max(1e-6, float(prior_var))
    mv = max(1e-6, float(meas_var))
    post_var = 1.0 / (1.0/pv + 1.0/mv)
    post_mean = post_var * (prior_mean/pv + meas_mean/mv)
    return {"mean": float(post_mean), "var": float(post_var)}

def confidence_from_var(var: float, scale: float = 0.25) -> float:
    # map variance to [0,1] confidence
    v = max(0.0, float(var))
    return max(0.0, min(1.0, 1.0 - (v/scale)))


def fuse_multi(sources: list[dict], base: dict | None = None) -> dict:
    """Sequential Gaussian fusion for multiple sources.
    sources: [{"mean":..,"var":..,"name":..}, ...]
    base: optional starting estimate {"mean":..,"var":..}
    """
    est = base or {"mean": sources[0]["mean"], "var": sources[0]["var"]}
    trace = []
    for s in sources:
        est = gaussian_fuse(est["mean"], est["var"], s["mean"], s["var"])
        trace.append({"name": s.get("name","src"), "posterior": est})
    return {"posterior": est, "trace": trace, "confidence": confidence_from_var(est["var"])}
