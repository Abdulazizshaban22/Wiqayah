
from __future__ import annotations
from typing import Any, Dict, Tuple
import os, json, hashlib
from datetime import datetime
from .reports import build_evidence_pdf

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def ensure_dir(p: str):
    os.makedirs(p, exist_ok=True)

def build_unified_evidence(kind: str, title: str, payload: dict) -> Tuple[dict, bytes, str]:
    """Return (evidence_json, pdf_bytes, sha256)."""
    evidence = {
        "kind": kind,
        "title": title,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "payload": payload,
    }
    pdf = build_evidence_pdf(title, evidence)
    h = sha256_bytes(pdf)
    return evidence, pdf, h

def persist_evidence(storage_dir: str, pack_id: str, evidence: dict, pdf: bytes) -> Tuple[str, str]:
    base = os.path.join(storage_dir, "evidence_packs", pack_id)
    ensure_dir(base)
    json_path = os.path.join(base, "evidence.json")
    pdf_path = os.path.join(base, "evidence.pdf")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(evidence, f, ensure_ascii=False, indent=2)
    with open(pdf_path, "wb") as f:
        f.write(pdf)
    return json_path, pdf_path
