Wiqayah Heritage Intelligence Platform (HIP) — Release v1.1.0
===========================================================

هذا الإصدار يحوّل Wiqayah OS إلى نواة منصة ذكاء تراثية عالمية (HIP) عبر "طبقة نتائج ذكاء قابلة للتدقيق".

ما الجديد
---------
1) AI Output Registry (AIInference)
   - جدول موحّد لتسجيل نتائج الذكاء الاصطناعي مع: المصدرية (provenance) + لقطة السياسة (policy) + الثقة/عدم اليقين.
   - الهدف: جعل كل مخرجات الذكاء قابلة للتدقيق والتحقق وبناء Evidence Packs.

2) AI v1 Router
   - مسارات API لإضافة واستعراض سجلات الذكاء:
     GET  /api/ai/v1/inferences
     POST /api/ai/v1/inferences
     GET  /api/ai/v1/inferences/{id}

3) قاعدة البيانات
   - إضافة Migration: 0008_ai_v1_output_registry

4) Fix: إضافة GeoAlchemy2 إلى متطلبات API
   - بسبب استخدام geoalchemy2 داخل نماذج ICH.

كيفية الترقية من v1.0.x
-----------------------
1) ارفع/اسحب الكود
2) شغّل migrations:
   - داخل services/api:
     alembic upgrade head
3) أعد تشغيل خدمة API

ملاحظات
-------
- هذا الإصدار يضيف "لبنة المؤسسة" للذكاء (Registry + Auditability).
- محركات CV (اكتشاف التدهور/كشف التغير) تتطلب بايبلاين بيانات وصور، ويمكن إضافتها كباتش لاحق.
