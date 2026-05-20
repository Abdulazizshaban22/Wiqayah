# Unified Architecture — Wiqayah OS

## طبقات المنتج
1) **Product Core**: Web + API + Worker (Decision OS + Evidence + Ops + Offline GIS).
2) **National Data Plane**: STAC (pgSTAC) + Tile service (TiTiler) + OGC API EDR (pygeoapi) + SensorThings (FROST).
3) **IAM & Policy**: Keycloak (OIDC/JWKS) + RBAC + Consent/PDPL Policy Engine.
4) **Observability**: Prometheus (metrics) + Grafana (dashboards) + Loki/Promtail (logs).

## لماذا هذا التقسيم؟
- STAC مصمم ليكون معيارًا بسيطًا ومرنًا لوصف الأصول الزمنية/المكانية واكتشافها، ويمكن تشغيله كطبقة مستقلة للتكامل الوطني.
- pgSTAC يوفّر مخطط PostgreSQL ووظائف بحث/تصفية قوية على مستوى قاعدة البيانات.
- TiTiler-PgSTAC يضيف طبقة Tiling ديناميكية فوق pgSTAC.
- pygeoapi يدعم OGC API - EDR كواجهة استرجاع بيانات بيئية/زمانية-مكانية.

