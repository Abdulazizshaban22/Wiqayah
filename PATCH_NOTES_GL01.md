# PATCH_NOTES — GL01 (GO LIVE READY)

## ✅ Enabled (functional)
- Decision OS routers enabled in API (`/api/matrix/*`, `/api/decisions/*`)
- Evidence Packs routers enabled in API (`/api/evidence/packs/*`)

## 🔐 RBAC aligned
- Keycloak realm roles expanded to match API expectations:
  viewer, contractor, field, architect, planner, heritage, reviewer, ops, admin

## 🗄️ Database / migrations
- Added Alembic runtime support (alembic.ini, env.py, script template)
- New migration: `0007_core_schema_bootstrap` to create core SQLModel tables
- App startup DDL now dev-only via `DB_SCHEMA_MODE=create`
- API container runs `alembic upgrade head` automatically when `DB_SCHEMA_MODE=migrate`

## 🌐 Web hardening
- `wiqayah_token` moved from localStorage -> sessionStorage (reduced persistence / XSS blast radius)

## 🧹 Clean-up
- Removed `__pycache__` folders and `.pyc` artifacts from the bundle
