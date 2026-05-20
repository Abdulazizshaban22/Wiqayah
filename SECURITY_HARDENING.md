# Security Hardening Summary

هذا الملف يوضح ما تم تفعيله افتراضيًا في production compose:

- إخفاء الخدمات الداخلية خلف شبكة Docker (بدون ports) مع فتح 80/443 فقط عبر Nginx.
- `no-new-privileges:true` + `cap_drop: ALL` لمعظم الخدمات.
- `read_only: true` + `tmpfs: /tmp` لـ api/worker لتقليل سطح الهجوم.
- تفعيل Headers أمنية في Nginx (HSTS, XFO, XCTO, Referrer-Policy, Permissions-Policy).
- تشغيل migrations تلقائيًا داخل API عبر `DB_SCHEMA_MODE=prod` (start.sh).

ملاحظة: الشهادة TLS يجب توفيرها من فريق البنية التحتية أو استبدال Nginx بموازن/بوابة مؤسسية.
