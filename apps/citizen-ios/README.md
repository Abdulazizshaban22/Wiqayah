# Wiqayah Citizen — iOS v2.2.1 Secure
هذه الحزمة تفعّل **requireAuth=true** وتضيف شاشة دخول بهوية وقاية + ملف Realm لـ Keycloak.

## ما الذي تحتاج تعديله؟
1) **Keycloak**
   - استورد `Keycloak/realm-wiqayah-citizen.json` (أو دمج محتواه مع Realmك الحالي).
   - تأكد من وجود Client: `wiqayah-citizen-ios`، نوع Public، Standard Flow + PKCE=S256.
   - أضف/عدّل Redirect: `wiqayah://oauth-callback*`.
   - فعّل User roles حسب الحاجة: admin / researcher / investor.

2) **iOS (التطبيق)**
   - `Sources/Config/AppConfig.swift`: غيّر `oidcIssuer` و`oidcClientId` وドومينات STAC/TiTiler.
   - Info.plist: أضف URL Scheme = `wiqayah`.
   - ضَع شعارك الحقيقي مكان `Resources/Branding/wiqayah-logo.svg` وأضف AppIcon إن رغبت.

3) **الأمان**
   - يمكن لاحقًا تفعيل `App Attest`/`DeviceCheck` وربط JWT Audience/Issuer بالتالي: Gateway → TiTiler/STAC.
   - قفل `/mosaic/register` و`/searches` في خادمك للتأكد من وجود Bearer JWT صحيح.

## اختبار سريع
- افتح التطبيق → Profile → تسجيل الدخول → ستحصل على JWT في Keychain.
- انتقل إلى Explorer → حرّك المنزلق الزمني → اضغط Refresh → سيتم تسجيل Mosaic عبر Bearer وإظهار البلاطات.

## ملاحظات
- هذا Patch فوق v2.1 أو v2.2. إن بدأت من الصفر، أنشئ مشروع SwiftUI وأضف الملفات.
- يمكن إضافة صفحة Terms/Privacy وربط APNs لاحقًا.
