# PATCH AI FOUNDATION 01

## ماذا أضفنا

1) جدول جديد لتخزين مخرجات الذكاء الاصطناعي مع المصدرية والحوكمة
- services/api/app/models_ai_v1.py
- الجدول: AIInference
- يخزن على أي كائن تم الاستدلال، لأي غرض، بأي نموذج وإصدار، مع الثقة وعدم اليقين، ...

2) واجهتان برمجيتان جديدتان
- POST /api/ai/v1/risk/heritage-integrity-index
- GET  /api/ai/v1/inferences

3) مؤشر سلامة تراثي متعدد المصادر
- يحول المدخلات الرئيسية إلى رقم واحد 0..100
- يحفظ trace قابل للتدقيق و... 

## كيف تستخدمه سريعاً

1) شغل الخدمات كالمعتاد
2) تأكد من أن المستخدم لديه دور viewer أو أعلى
3) نادِ POST /api/ai/v1/risk/heritage-integrity-index مع payload

مثال payload
- object_type: asset
- object_id: UUID
- sensor_risk: 0.2
- hazard_exposure: 0.4
- material: mudbrick
- significance: 0.8
- purpose: monitoring

ثم راجع السجل عبر GET /api/ai/v1/inferences?object_type=asset&object_id=...

## ملاحظة تشغيلية

- في بيئات التطوير يمكن استخدام DB_SCHEMA_MODE=create لإنشاء الجداول تلقائياً
- في الإنتاج يفضّل إضافة ترحيلات قاعدة بيانات ...
