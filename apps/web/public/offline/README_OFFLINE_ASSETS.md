Offline-Complete GIS assets (MapLibre)
=====================================

هدف هذا المجلد: جعل خرائط الـVector تعمل بدون أي اتصال (بدون اعتماد على glyphs/sprites أو style خارجي).

المحتوى:
- styles/wiqayah_offline_style.json  (style محلي)
- glyphs/  (ضع هنا مجلدات fontstack/{range}.pbf)
- sprites/ (ضع sprite.json + sprite.png باسم: sprite.json / sprite.png)

ملاحظة:
- افتراضيًا لدينا scaffold فقط. للحصول على Labels كاملة Offline:
  1) وفّر glyphs (pbf) + sprites (png/json) من حزمة Style مفتوحة أو مولّد glyphs.
  2) ضعها في المسارات أعلاه بدون تغيير أسماء الملفات.

المنصة ستقوم بـ:
- Cache لهذه الملفات عبر Service Worker.
- استخدام style محلي عند فتح Vector Map عبر Field Mobile.
