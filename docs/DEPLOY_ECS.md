# نشر Wiqayah OS على AWS (ECS/Fargate)

ينشر هذا الريبو **منتج واحد** على AWS:
- Web (Next.js)
- API (FastAPI)
- Worker (خلفية)
- Keycloak (OIDC) على المسار `/auth`

والـTerraform ينشئ:
- ALB + HTTPS + Path Routing
- ECS/Fargate + ECR
- RDS Postgres
- EFS لـ `/data/uploads`

---

## قبل البداية
### متطلبات الشبكة
- VPC موجود مسبقًا.
- **Public subnets** للـ ALB.
- **Private subnets** للـ ECS/RDS/EFS (موصى به) + NAT Gateway.
  - إذا ما عندك Private/NAT: استخدم Public subnets أيضًا وفعّل `assign_public_ip=true`.

### متطلبات الدومين
- أنشئ ACM Certificate للدومين (مثال: `wiqayah.example.com`).
- اربط الدومين لاحقًا بـ ALB (CNAME أو Alias record حسب Route53).

---

## 1) تشغيل Terraform (يدوي)
داخل:
`infra/terraform`

1) انسخ القيم:
```bash
cp terraform.tfvars.example terraform.tfvars
```
2) عدّل `terraform.tfvars` بالقيم الحقيقية (VPC/Subnets/Certificate/DB password).
3) (موصى به) State Remote:
- أنشئ S3 bucket + DynamoDB table
- انسخ `backend.tf.example` إلى `backend.tf` وعدّل القيم

4) نفّذ:
```bash
terraform init
terraform apply
```

### بعد `terraform apply`
ستحصل على Outputs أهمها:
- `alb_dns_name` (تربطه بالدومين)
- `keycloak_admin_password` (لأول دخول)

---

## 2) بناء الصور ودفعها إلى ECR
Terraform ينشئ ECR repos:
- `${project_name}-${environment}-api`
- `${project_name}-${environment}-web`
- `${project_name}-${environment}-worker`
- `${project_name}-${environment}-keycloak`

### مثال CLI
```bash
AWS_REGION=me-central-1
TAG=v1.0.0

# Login ECR
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.$AWS_REGION.amazonaws.com

# API
docker build -t api:$TAG ./services/api
docker tag api:$TAG <ECR_API_URL>:$TAG
docker push <ECR_API_URL>:$TAG

# WEB (مهم: NEXT_PUBLIC_* تُحقن وقت البناء وليس وقت التشغيل)
docker build -t web:$TAG ./apps/web \
  --build-arg NEXT_PUBLIC_API_BASE=https://<domain> \
  --build-arg NEXT_PUBLIC_KEYCLOAK_URL=https://<domain>/auth \
  --build-arg NEXT_PUBLIC_KEYCLOAK_REALM=wiqayah \
  --build-arg NEXT_PUBLIC_KEYCLOAK_CLIENT_ID=wiqayah-web \
  --build-arg NEXT_PUBLIC_ENABLE_DEV_SEED=false
docker tag web:$TAG <ECR_WEB_URL>:$TAG
docker push <ECR_WEB_URL>:$TAG

# WORKER
docker build -t worker:$TAG ./services/worker
docker tag worker:$TAG <ECR_WORKER_URL>:$TAG
docker push <ECR_WORKER_URL>:$TAG

# KEYCLOAK (build from infra/keycloak)
docker build -t keycloak:$TAG ./infra/keycloak
docker tag keycloak:$TAG <ECR_KEYCLOAK_URL>:$TAG
docker push <ECR_KEYCLOAK_URL>:$TAG
```

---

## 3) إجبار إعادة النشر (Force New Deployment)
بعد دفع الصور، اجبر ECS على سحبها:
```bash
aws ecs update-service --cluster <CLUSTER_NAME> --service <SERVICE_WEB> --force-new-deployment
aws ecs update-service --cluster <CLUSTER_NAME> --service <SERVICE_API> --force-new-deployment
aws ecs update-service --cluster <CLUSTER_NAME> --service <SERVICE_KEYCLOAK> --force-new-deployment
aws ecs update-service --cluster <CLUSTER_NAME> --service <SERVICE_WORKER> --force-new-deployment
```

الأسماء مبنية كالتالي:
- Cluster: `${project_name}-${environment}-cluster`
- Services: `${project_name}-${environment}-web|api|keycloak|worker`

---

## 4) أول دخول وتهيئة المستخدمين
- Keycloak: `https://<domain>/auth`
  - Username: `admin`
  - Password: من output `keycloak_admin_password`
- أنشئ Users + أعطهم Roles: `viewer/reviewer/ops/admin`.

---

## ملاحظات تشغيلية
- API Health: `https://<domain>/health`
- API Docs: `https://<domain>/docs`
- التخزين: API يكتب على EFS `/data/uploads` (مناسب للـ MVP/الإنتاج المبكر).
- الـ Worker يحتوي Mosquitto كـ sidecar (broker=localhost) لتبسيط التشغيل. إذا رغبت تفصل MQTT كبنية مستقلة لاحقًا، افصلها إلى خدمة مستقلة أو استبدلها بـ AWS IoT Core.
- Worker task يحتوي Mosquitto كـ sidecar (MQTT داخلي) — قابل لاحقًا للاستبدال بـ AWS IoT Core أو Broker مستقل.
