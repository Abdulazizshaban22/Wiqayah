# Wiqayah HIP v1.1.0 — Production Runbook (On‑Prem)

## 1) المتطلبات
- Docker + Docker Compose (v2)
- DNS أو IP ثابت لـ PUBLIC_BASE_URL
- شهادة TLS (tls.crt / tls.key) داخل `infra/nginx/certs/`

## 2) إعداد المتغيرات
1) انسخ ملف البيئة:
   - `cp .env.prod.example .env.prod`
2) عدّل القيم (خصوصًا كلمات المرور والـ PUBLIC_BASE_URL).

## 2.1) تجهيز مجلد الرفع (Uploads)
نسخة Production+ تشغّل API/Worker/Web كمستخدم غير root (uid=10001) فلابد أن يكون مجلد الرفع قابلًا للكتابة:

```bash
mkdir -p ./data/uploads
chown -R 10001:10001 ./data/uploads
```

## 3) تجهيز سكربت قاعدة البيانات
قبل أول تشغيل فقط:

```bash
set -a
. ./.env.prod
set +a
./scripts/render_postgres_init.sh
```

## 3.1) (اختياري) تفعيل مراقبة Prometheus بشكل محمي
إذا رغبت بتشغيل المراقبة عبر profile "observability"، جهّز توكن /metrics (Bearer token) مرة واحدة:

```bash
set -a
. ./.env.prod
set +a
./scripts/render_metrics_token.sh
```

## 4) تشغيل الإنتاج
```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

إذا رغبت بتشغيل المراقبة:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml --profile observability up -d --build
```

## 5) التحقق
- `https://<PUBLIC_HOST>/` واجهة النظام
- `https://<PUBLIC_HOST>/health` صحة الـAPI
- Keycloak: `https://<PUBLIC_HOST>/auth/`

## 6) تحديثات
```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml pull
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

## 7) ملاحظات أمنية
- لا تفتح منافذ postgres/mosquitto للخارج.
- قاعدة Keycloak مفصولة بقاعدة Postgres مستقلة (keycloak_db) لخفض مخاطر الاختلاط.
- غيّر جميع كلمات المرور والـ INTERNAL_SHARED_SECRET.
- راجع Security Headers في `infra/nginx/conf.d/wiqayah.conf`.
