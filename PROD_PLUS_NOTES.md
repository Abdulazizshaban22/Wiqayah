# Wiqayah HIP v1.1.0 — Production+ Notes

هذه الحزمة تضيف تشديدات إضافية فوق Production:

1) تشغيل الخدمات كمستخدم غير root
- api / worker / web تعمل كمستخدم uid=10001
- تأكد من صلاحيات مجلد الرفع: `chown -R 10001:10001 ./data/uploads`

2) Nginx Rate Limiting
- حدود افتراضية على /api و /sensorthings و /auth
- يمكن تعديل القيم داخل `infra/nginx/nginx.conf` و `infra/nginx/conf.d/wiqayah.conf`

3) حماية /metrics
- لا يتم تعريض /metrics على الـEdge (Nginx يرجع 404)
- عند تشغيل profile observability، يقوم Prometheus بالـscrape داخليًا من api:8000/metrics
- /metrics محمي عبر `INTERNAL_SHARED_SECRET` (Bearer token)
- جهّز ملف التوكن مرة واحدة: `./scripts/render_metrics_token.sh`

4) فصل قاعدة بيانات Keycloak
- تمت إضافة خدمة `keycloak_db` (Postgres مستقل)
- قاعدة بيانات التطبيق تظل على PostGIS (service: postgres)

