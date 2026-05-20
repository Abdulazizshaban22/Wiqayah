
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple
import math

def clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))

def _norm_score(score: float, scale: float) -> float:
    if scale <= 0:
        return 0.0
    return clamp01(score / scale)

def score_matrix(sectors: list[dict], criteria: list[dict], options: list[dict]) -> dict:
    """Compute weighted option scores with breakdown.

    sectors: [{id,name,weight}]
    criteria: [{id,name,weight,scale?}]  default scale=5
    options: [{id,label,impacts:{sector_id:{criterion_id:score}}}]
    """
    # Defaults
    sec_w = {s.get("id"): float(s.get("weight", 1.0)) for s in sectors}
    crit_w = {c.get("id"): float(c.get("weight", 1.0)) for c in criteria}
    crit_scale = {c.get("id"): float(c.get("scale", 5.0) or 5.0) for c in criteria}

    # Normalization constants
    total_sec = sum(max(0.0, w) for w in sec_w.values()) or 1.0
    total_crit = sum(max(0.0, w) for w in crit_w.values()) or 1.0

    results = {"options": [], "normalization": {"sectors": total_sec, "criteria": total_crit}}

    for opt in options:
        impacts = opt.get("impacts", {}) or {}
        per_sector = {}
        weighted_sum = 0.0
        covered = 0

        for sid, sw in sec_w.items():
            if sw <= 0:
                continue
            sect_imp = impacts.get(sid, {}) or {}
            sect_sum = 0.0
            sect_cov = 0
            for cid, cw in crit_w.items():
                if cw <= 0:
                    continue
                if cid in sect_imp:
                    s = float(sect_imp.get(cid, 0.0))
                    sect_sum += cw * _norm_score(s, crit_scale.get(cid, 5.0))
                    sect_cov += 1
            sect_score = sect_sum / total_crit
            per_sector[sid] = {"score": sect_score, "covered": sect_cov}
            weighted_sum += sw * sect_score
            covered += sect_cov

        overall = weighted_sum / total_sec
        confidence = math.log1p(covered) / math.log1p(max(50, len(sectors)*len(criteria)))  # 0..1-ish
        results["options"].append({
            "id": opt.get("id"),
            "label": opt.get("label",""),
            "score": round(overall, 6),
            "confidence": round(clamp01(confidence), 6),
            "breakdown": per_sector
        })

    results["options"] = sorted(results["options"], key=lambda x: (x["score"], x["confidence"]), reverse=True)
    return results
