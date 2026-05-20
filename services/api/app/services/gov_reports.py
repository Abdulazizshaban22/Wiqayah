from __future__ import annotations
from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

def _line(c, x, y, text, font='Helvetica', size=10):
    c.setFont(font, size)
    c.drawString(x, y, text)

def _kv(c, x, y, k, v):
    c.setFont('Helvetica-Bold', 10); c.drawString(x, y, k)
    c.setFont('Helvetica', 10); c.drawString(x+55*mm, y, str(v)[:120])

def build_periodic_pdf(title: str, content: dict) -> bytes:
    buff = BytesIO(); c = canvas.Canvas(buff, pagesize=A4)
    width, height = A4
    c.setTitle(title)
    c.setFont('Helvetica-Bold', 18); c.drawString(20*mm, height-25*mm, title)
    c.setFont('Helvetica', 10); c.drawString(20*mm, height-35*mm, 'UNESCO-style monitoring package (Wiqayah)')
    c.setFont('Helvetica', 9); c.drawString(20*mm, height-45*mm, f'Generated: {datetime.utcnow().isoformat()}Z')
    c.showPage()

    meta = content.get('meta', {}) or {}
    site = content.get('site', {}) or {}
    indicators = content.get('indicators', []) or []
    findings = content.get('findings', []) or []
    actions = content.get('actions', []) or []

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '1) Site & Period')
    y = height-35*mm
    _kv(c, 20*mm, y, 'Site', site.get('name','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Code', site.get('code','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Period', f"{meta.get('period_start','')} → {meta.get('period_end','')}"); y -= 8*mm
    _kv(c, 20*mm, y, 'Prepared by', meta.get('prepared_by','')); y -= 8*mm
    c.showPage()

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '2) Monitoring Indicators')
    c.setFont('Helvetica', 10)
    y = height-35*mm
    if not indicators:
        c.drawString(20*mm, y, '(no indicators)')
    else:
        for i,ind in enumerate(indicators[:40], 1):
            name = ind.get('name','')
            freq = ind.get('frequency','')
            val = ind.get('value','')
            c.drawString(20*mm, y, f"{i}. {name} | {freq} | {val}")
            y -= 6*mm
            if y < 20*mm:
                c.showPage(); y = height-25*mm
    c.showPage()

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '3) Findings')
    c.setFont('Helvetica', 10)
    y = height-35*mm
    if not findings:
        c.drawString(20*mm, y, '(no findings)')
    else:
        for i,f in enumerate(findings[:60], 1):
            c.drawString(20*mm, y, f"- {str(f)[:120]}")
            y -= 6*mm
            if y < 20*mm:
                c.showPage(); y = height-25*mm
    c.showPage()

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '4) Actions & Commitments')
    c.setFont('Helvetica', 10)
    y = height-35*mm
    if not actions:
        c.drawString(20*mm, y, '(no actions)')
    else:
        for i,a in enumerate(actions[:60], 1):
            c.drawString(20*mm, y, f"- {str(a)[:120]}")
            y -= 6*mm
            if y < 20*mm:
                c.showPage(); y = height-25*mm
    c.showPage()

    c.save();
    return buff.getvalue()

def build_hia_pdf(title: str, hia_row: dict, content: dict) -> bytes:
    buff = BytesIO(); c = canvas.Canvas(buff, pagesize=A4)
    width, height = A4
    c.setTitle(title)
    c.setFont('Helvetica-Bold', 18); c.drawString(20*mm, height-25*mm, title)
    c.setFont('Helvetica', 10); c.drawString(20*mm, height-35*mm, 'Heritage Impact Assessment (HIA) package')
    c.setFont('Helvetica', 9); c.drawString(20*mm, height-45*mm, f'Generated: {datetime.utcnow().isoformat()}Z')
    c.showPage()

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '1) Project Summary')
    y = height-35*mm
    _kv(c, 20*mm, y, 'Site code', hia_row.get('site_code','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Site name', hia_row.get('site_name','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Project', hia_row.get('project_name','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Status', hia_row.get('status','')); y -= 8*mm
    c.showPage()

    sections = [
        ('2) OUV & Attributes', content.get('ouv', '')),
        ('3) Baseline Condition', content.get('baseline', '')),
        ('4) Impact Pathways', content.get('impacts', '')),
        ('5) Mitigations', content.get('mitigations', '')),
        ('6) Residual Risk & Recommendation', content.get('recommendation', '')),
    ]
    for title_s, body in sections:
        c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, title_s)
        c.setFont('Helvetica', 10)
        y = height-35*mm
        txt = str(body or '(not provided)')
        # naive wrap
        for line in [txt[i:i+100] for i in range(0, len(txt), 100)][:120]:
            c.drawString(20*mm, y, line)
            y -= 6*mm
            if y < 20*mm:
                c.showPage(); y = height-25*mm
        c.showPage()

    c.save();
    return buff.getvalue()

def build_drill_pdf(title: str, drill_row: dict, playbook: dict, schedule: dict) -> bytes:
    buff = BytesIO(); c = canvas.Canvas(buff, pagesize=A4)
    width, height = A4
    c.setTitle(title)
    c.setFont('Helvetica-Bold', 18); c.drawString(20*mm, height-25*mm, title)
    c.setFont('Helvetica', 10); c.drawString(20*mm, height-35*mm, 'Disaster Risk Management Drill (UNESCO/ICCROM style)')
    c.setFont('Helvetica', 9); c.drawString(20*mm, height-45*mm, f'Generated: {datetime.utcnow().isoformat()}Z')
    c.showPage()

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '1) Drill Setup')
    y = height-35*mm
    _kv(c, 20*mm, y, 'Site code', drill_row.get('site_code','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Name', drill_row.get('name','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Scenario', drill_row.get('scenario','')); y -= 8*mm
    _kv(c, 20*mm, y, 'Schedule', str(schedule)[:120]); y -= 8*mm
    c.showPage()

    c.setFont('Helvetica-Bold', 14); c.drawString(20*mm, height-20*mm, '2) Playbook')
    c.setFont('Helvetica', 10)
    y = height-35*mm
    steps = playbook.get('steps', []) if isinstance(playbook, dict) else []
    if not steps:
        c.drawString(20*mm, y, '(no steps configured)')
    else:
        for i,s in enumerate(steps[:80], 1):
            c.drawString(20*mm, y, f"{i}. {str(s)[:120]}")
            y -= 6*mm
            if y < 20*mm:
                c.showPage(); y = height-25*mm
    c.showPage()
    c.save();
    return buff.getvalue()
