from __future__ import annotations
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from datetime import datetime

def _kv(c, x, y, k, v):
    c.setFont("Helvetica-Bold", 10); c.drawString(x, y, k)
    c.setFont("Helvetica", 10); c.drawString(x+45*mm, y, str(v))

def build_evidence_pdf(title: str, evidence: dict) -> bytes:
    buff = BytesIO()
    c = canvas.Canvas(buff, pagesize=A4)
    width, height = A4
    c.setTitle(title)

    c.setFont("Helvetica-Bold", 18)
    c.drawString(20*mm, height-25*mm, title)
    c.setFont("Helvetica", 11)
    c.drawString(20*mm, height-35*mm, "Wiqayah Evidence Pack (v2)")
    c.setFont("Helvetica", 9)
    c.drawString(20*mm, height-45*mm, f"Generated: {datetime.utcnow().isoformat()}Z")
    c.showPage()

    case = evidence.get("case", {})
    asset = evidence.get("asset", {})
    alert = evidence.get("alert", {})
    trace = alert.get("decision_trace", {}) if isinstance(alert.get("decision_trace", {}), dict) else {}

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "1) Case Summary")
    y = height-35*mm
    _kv(c, 20*mm, y, "Case ID", case.get("id","")); y -= 8*mm
    _kv(c, 20*mm, y, "Status", case.get("status","")); y -= 8*mm
    _kv(c, 20*mm, y, "Asset", asset.get("name_en","")); y -= 8*mm
    _kv(c, 20*mm, y, "Risk score", alert.get("risk_score","")); y -= 8*mm
    _kv(c, 20*mm, y, "Confidence", alert.get("confidence","")); y -= 8*mm
    _kv(c, 20*mm, y, "Taxonomy", alert.get("taxonomy","")); y -= 8*mm
    _kv(c, 20*mm, y, "Severity", trace.get("severity","")); y -= 8*mm
    c.showPage()

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "2) Decision Trace")
    c.setFont("Helvetica", 10)
    y = height-32*mm
    c.drawString(20*mm, y, "Components (0..1):"); y -= 8*mm
    comps = trace.get("components", {}) if isinstance(trace.get("components", {}), dict) else {}
    for k,v in comps.items():
        c.drawString(22*mm, y, f"- {k}: {v:.3f}" if isinstance(v,(int,float)) else f"- {k}: {v}")
        y -= 6*mm
        if y < 20*mm:
            c.showPage(); y = height-25*mm
    c.showPage()

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "3) Governance Notes")
    c.setFont("Helvetica", 10)
    c.drawString(20*mm, height-32*mm, "Binds: Issue → Data → Decision → Actions (Audit-ready).")
    c.drawString(20*mm, height-40*mm, "Attachments and field verification are linked to the case.")
    c.showPage()

    c.save()
    return buff.getvalue()


def build_soc_pdf(title: str, site: dict, monitoring: dict, risks: dict) -> bytes:
    # State of Conservation (SoC) scaffold: OUV + attributes + threats + monitoring indicators
    buff = BytesIO()
    c = canvas.Canvas(buff, pagesize=A4)
    width, height = A4
    c.setTitle(title)

    c.setFont("Helvetica-Bold", 18)
    c.drawString(20*mm, height-25*mm, title)
    c.setFont("Helvetica", 10)
    c.drawString(20*mm, height-35*mm, "SoC/Periodic scaffold aligned to UNESCO monitoring & reporting concepts.")
    c.setFont("Helvetica", 9)
    c.drawString(20*mm, height-45*mm, f"Generated: {datetime.utcnow().isoformat()}Z")
    c.showPage()

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "1) Outstanding Universal Value (OUV) Summary")
    c.setFont("Helvetica", 10)
    y = height-35*mm
    ouven = (site.get("ouv_summary_en","") or "")[:1200]
    c.drawString(20*mm, y, ouven if ouven else "(not provided)")
    c.showPage()

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "2) Attributes & Threats")
    c.setFont("Helvetica", 10)
    y = height-35*mm
    attrs = site.get("attributes", {}) or {}
    threats = site.get("threats", {}) or {}
    c.drawString(20*mm, y, "Key attributes supporting OUV:"); y -= 8*mm
    for k,v in list(attrs.items())[:18]:
        c.drawString(22*mm, y, f"- {k}: {str(v)[:90]}"); y -= 6*mm
        if y < 20*mm:
            c.showPage(); y = height-25*mm
    y -= 6*mm
    c.drawString(20*mm, y, "Current/Potential threats:"); y -= 8*mm
    for k,v in list(threats.items())[:18]:
        c.drawString(22*mm, y, f"- {k}: {str(v)[:90]}"); y -= 6*mm
        if y < 20*mm:
            c.showPage(); y = height-25*mm
    c.showPage()

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "3) Monitoring Indicators (Plan)")
    c.setFont("Helvetica", 10)
    y = height-35*mm
    indicators = (monitoring.get("indicators") or [])
    if not indicators:
        c.drawString(20*mm, y, "(no indicators configured)")
    else:
        for ind in indicators[:30]:
            name = ind.get("name","")
            freq = ind.get("frequency","")
            owner = ind.get("owner","")
            c.drawString(20*mm, y, f"- {name} | {freq} | {owner}"); y -= 6*mm
            if y < 20*mm:
                c.showPage(); y = height-25*mm
    c.showPage()

    c.setFont("Helvetica-Bold", 14)
    c.drawString(20*mm, height-20*mm, "4) Risk Snapshot")
    c.setFont("Helvetica", 10)
    y = height-35*mm
    c.drawString(20*mm, y, f"Open alerts: {risks.get('open_alerts', 0)}"); y -= 8*mm
    c.drawString(20*mm, y, f"Avg risk (latest): {float(risks.get('avg_latest_risk', 0.0)):.2f}"); y -= 8*mm
    c.drawString(20*mm, y, "Use this section for Reactive Monitoring justification if required.")
    c.showPage()

    c.save()
    return buff.getvalue()
