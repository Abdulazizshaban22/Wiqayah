# Wiqayah OS — Terraform (ECS/Fargate + ALB + RDS + EFS)

هذه الحزمة تنشر **منتج واحد** (Web + API + Worker + Keycloak) على AWS باستخدام:
- ECS/Fargate
- Application Load Balancer (Path-based routing)
- RDS Postgres (لـ Wiqayah + Keycloak)
- EFS (لـ /data/uploads داخل API)

## المسارات بعد النشر
- `https://<domain>/` — Web
- `https://<domain>/api/...` — API
- `https://<domain>/docs` — API Docs
- `https://<domain>/auth/...` — Keycloak

## المتطلبات
- Terraform >= 1.6
- AWS Account + VPC/Subnets + ACM Certificate

## 1) تجهيز المتغيرات
انسخ المثال ثم عدّل:
```bash
cp terraform.tfvars.example terraform.tfvars
```

## 2) State (موصى به)
يفضّل S3 backend + DynamoDB lock.
- أنشئ S3 Bucket و DynamoDB Table
- ثم استخدم `backend.tf.example` كمرجع.

## 3) تطبيق
```bash
terraform init
terraform apply
```

## 4) أول دخول
بعد النشر:
- ادخل Keycloak: `https://<domain>/auth`
- أنشئ مستخدم وامنحه Role (admin/reviewer/viewer/...)

> ملاحظة: هذه البنية مصممة كـ **Baseline جاهز للإنتاج**، ويمكن لاحقًا فصل قاعدة بيانات Keycloak أو نقل التخزين من EFS إلى S3.
