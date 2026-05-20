# Migration: HS256 JWT -> OIDC/JWKS (Keycloak)

## الهدف
تحويل التحقق من التوكن في `services/api` من HS256 secret إلى OIDC (Issuer + jwks_uri) عبر Discovery.

## الخطوات
1) إنشاء Realm + Client (wiqayah-api) داخل Keycloak.
2) تفعيل Discovery endpoint: `/.well-known/openid-configuration` واستخدام `jwks_uri`.
3) تحديث API middleware:
   - قبول `Authorization: Bearer <access_token>`
   - التحقق من issuer/audience
   - caching للمفاتيح (JWKS)



## ملاحظة (Docker Local Dev)
- المتصفح يرى Keycloak على `http://localhost:8080/auth` لذلك `iss` في التوكن = `http://localhost:8080/auth/realms/wiqayah`.
- لكن الـ API داخل Docker يحتاج يصل Keycloak عبر اسم الخدمة `keycloak`.

الحل المعتمد في هذا الريبو:
- `OIDC_ISSUER_URL=http://localhost:8080/auth/realms/wiqayah`
- `OIDC_DISCOVERY_URL=http://keycloak:8080/auth/realms/wiqayah` (اختياري)
- `OIDC_JWKS_URL=http://keycloak:8080/auth/realms/wiqayah/protocol/openid-connect/certs`
