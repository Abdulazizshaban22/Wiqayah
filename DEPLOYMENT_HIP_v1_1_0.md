DEPLOYMENT — Wiqayah HIP v1.1.0
==============================

تشغيل محلي (On‑prem)
--------------------
1) انسخ ملف البيئة:
   - cp .env.example .env
2) عدّل قيم DB و Keycloak و CORS حسب بيئتكم.
3) شغّل:
   - docker compose up -d --build

قاعدة البيانات والمigrations
---------------------------
داخل حاوية API (أو داخل services/api):
  - alembic upgrade head

التحقق
-------
- Health:
  GET /health
- AI Registry:
  GET /api/ai/v1/inferences

ملاحظات أمن وتشغيل
-------------------
- في الإنتاج: شغّل migrations في مرحلة الإقلاع (entrypoint) قبل تشغيل uvicorn.
- فعّل سياسات CORS من متغير CORS_ALLOW_ORIGINS.
