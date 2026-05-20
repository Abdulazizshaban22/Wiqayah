# GL02 FIX01 — Patch Notes (v1.0.2)

## What was fixed (high impact)
1) **Model/Router mismatches** that could crash runtime:
   - Case fields expected by API/Agents (title_ar/title_en) were missing.
   - Evidence generation for drills referenced fields not present in DisasterDrill/DrillRun.
   - Notification model contained duplicated fields (copy/paste artifact).

2) **Governance v10 PDPL consent parsing bug**
   - payload.get("subject_type" or "data_subject") always returned the wrong key.
   - Same issue for purpose/evidence_url.

3) **Decision trace author bug**
   - used u.id (not present on Principal) → switched to u.sub.

4) **Security hardening**
   - v9 routers (ICH + Twin tiling) were exposed without auth; now guarded with require_role.
   - This reduces object-level access risks.

5) **Performance**
   - internal ingest no longer loads all observations; it fetches last 480 points only.

## Ops note
- DB schema changed (new columns in Case and WorkOrder). If you have an existing Postgres volume created before this patch, recreate it or run migrations.
