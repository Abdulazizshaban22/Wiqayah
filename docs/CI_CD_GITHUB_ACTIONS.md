# CI/CD — GitHub Actions (Build + Deploy)

هذا الريبو يحتوي:
- `ci.yml` (Build/Smoke)
- `deploy.yml` (Terraform Apply + Build & Push ECR + Force New Deployment)

> ملاحظة: النشر يتطلب إعداد AWS Credentials عبر GitHub OIDC (موصى به) أو Access Keys.

---

## 1) إعداد AWS Auth (OIDC موصى به)
1) أنشئ IAM Role يدعم GitHub OIDC.
2) امنح role صلاحيات على: ECS, ECR, ALB, RDS, EFS, IAM, CloudWatch Logs.
3) داخل GitHub Repo > Settings > Secrets and variables:
- Secret: `AWS_ROLE_TO_ASSUME`
- Variable: `AWS_REGION`

(بديل أقل أمانًا: `AWS_ACCESS_KEY_ID` و `AWS_SECRET_ACCESS_KEY`)

---

## 2) متغيرات Terraform عبر GitHub Variables/Secrets
Workflow يستخدم `TF_VAR_*`.

### Variables (غير حساسة)
- `TF_VAR_aws_region`
- `TF_VAR_project_name`
- `TF_VAR_environment`
- `TF_VAR_domain_name`
- `TF_VAR_certificate_arn`
- `TF_VAR_vpc_id`
- `TF_VAR_public_subnet_ids`  (JSON string مثل: `["subnet-a","subnet-b"]`)
- `TF_VAR_private_subnet_ids` (JSON string)

### Secrets (حساسة)
- `TF_VAR_db_password`
- (اختياري) `TF_VAR_internal_shared_secret`

---

## 3) Backend (State Remote)
إذا تستخدم S3 backend:
- Secret: `TF_BACKEND_BUCKET`
- Secret: `TF_BACKEND_DDB_TABLE`
- Variable: `TF_BACKEND_KEY` (مثال: `wiqayah-os/prod/terraform.tfstate`)

---

## 4) تشغيل النشر
- من Actions شغّل Workflow: **deploy** (workflow_dispatch)
- أو اربطها بوسوم الإصدار `v*` (مثال `v1.0.0`)

Workflow يعمل التالي:
1) Terraform Apply (ينشئ/يحدّث infra)
2) Build images (api/web/worker/keycloak)
3) Push to ECR
4) Force new deployment على ECS services

---

## استكشاف الأخطاء
- إذا الـServices تفشل في أول مرة: تأكد أن الصور تم دفعها إلى ECR بنفس `image_tag`.
- إذا Private subnets بدون NAT: فعّل `assign_public_ip=true` أو أضف NAT.
