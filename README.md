# Wiqayah OS — Official Monorepo (v1)

هذا الريبو هو **منتج واحد رسمي** لمنظومة **Wiqayah OS** — مرتب وواضح ويحتوي كل ما يلزم للتشغيل والتطوير والنشر.

## المحتوى
- **apps/web**: واجهة المستخدم (Next.js).
- **services/api**: Backend (FastAPI + PostGIS) — Decision OS + Governance v10 (Consent/Audit/Exports) + GIS Packs.
- **services/worker**: معالجة خلفية + Ingest (MQTT) مع حماية Internal Token.
- **infra/**:
  - **keycloak**: IAM (OIDC) — Realm + Clients + Roles + Dockerfile (import realm).
  - **terraform**: نشر AWS ECS/Fargate + ALB + RDS + EFS.
  - **mosquitto**: إعداد MQTT للتطوير المحلي.
- **observability/**: مكدس مراقبة محلي (اختياري).
- **docs/**: معمارية، RBAC، حوكمة PDPL/Consent، Runbooks.

---

## تشغيل محلي (Local Dev)
### المتطلبات
- Docker + Docker Compose

### تشغيل
```bash
cp .env.example .env
make dev
```

### الروابط
- Web: http://localhost:3000
- API Docs: http://localhost:8000/docs
- Keycloak: http://localhost:8080/auth

### أول مرة تشغل (إنشاء مستخدم)
- افتح Keycloak Admin Console: http://localhost:8080/auth (admin/admin)
- اختر Realm: wiqayah
- Users -> Add user -> Credentials -> Set password (Temporary=OFF)
- Role mapping: أضف realm role: admin

> **ملاحظة مهمة (Local Dev + Docker):**
> توكن Keycloak من المتصفح يكون `iss` = `http://localhost:8080/auth/realms/wiqayah`.
> لذلك نضبط `OIDC_ISSUER_URL` على localhost، ونضبط `OIDC_DISCOVERY_URL`/`OIDC_JWKS_URL` على `http://keycloak:8080/...` داخل شبكة Docker.

---

## الأمن والهوية (OIDC)
- النظام يعتمد **OIDC/JWKS فقط** (Keycloak).
- Roles موجودة في realm ويمكن ربطها مع RBAC داخل الـ API.
- محليًا: استخدمنا override لمسار discovery/JWKS لأن issuer مختلف عن مسار الشبكة داخل Docker.

اقرأ: `docs/runbooks/AUTH_OIDC_MIGRATION.md`

---

## النشر على AWS (ECS/Fargate)
حزمة Terraform جاهزة داخل:
- `infra/terraform`

اقرأ:
- `infra/terraform/README.md`
- `docs/DEPLOY_ECS.md`

> ملاحظة: أول نشر عبر Terraform ينشئ البنية و ECR. بعد ذلك يتم بناء الصور ودفعها إلى ECR ثم Force New Deployment لتشغيل الخدمات.


## Wiqayah HIP (v1.1.0)

هذا الإصدار يضيف AI Output Registry (AIInference) لبناء نتائج ذكاء قابلة للتدقيق.
راجع:
- RELEASE_NOTES_HIP_v1_1_0.md
- DEPLOYMENT_HIP_v1_1_0.md

