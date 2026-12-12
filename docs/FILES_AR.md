# خريطة ملفات مشروع معرض البغدادي

## الملفات الأساسية

- `backend/api.py` — واجهات العمليات المحلية وتسجيل الدخول والمبيعات والمستعمل والأقساط والتحصيل والتقارير.
- `backend/db.py` — اتصالات SQLite والمعاملات وتهيئة المخطط.
- `backend/paths.py` — مسارات قاعدة البيانات والنسخ والسجلات خارج مجلد التثبيت.
- `database/schema.sql` — جداول العملاء والضامنين والأجهزة وIMEI والمبيعات والعقود والأقساط والخزينة والمخزون.
- `frontend/dist/index.html` — صفحة بدء واجهة البرنامج.
- `frontend/dist/assets/app.js` — وظائف الواجهة العربية.
- `frontend/dist/assets/styles.css` — التصميم والثيمات الأربعة وألوان النصوص.
- `frontend/dist/fonts/` — ملفات Cairo المحلية بالأوزان المتاحة.
- `assets/icons/` — مصدر SVG وأحجام PNG وأيقونة Windows ICO.

## ملفات Windows EXE وSetup

- `desktop/main.py` — تشغيل الخدمة المحلية والنافذة المستقلة واختبار تشغيل الحزمة.
- `desktop/window_host.py` — نافذة WebView2 الأصلية وفحص متطلبات التشغيل.
- `desktop/BaghdadiMobileERP.spec` — إعداد PyInstaller وتجميع الكود وواجهة ZIP.
- `desktop/version_info.txt` — بيانات المنتج واسم المعرض العربي في خصائص EXE.
- `desktop/build_windows.bat` — بناء النسخة وإجراء اختبار تشغيل سريع.
- `desktop/requirements-windows.txt` — إصدارات مكتبات بناء Windows.
- `installer/BaghdadiSetup.iss` — سكربت المثبت العربي وإخفاء `_internal` والمحافظة على البيانات.
- `tools/prepare_prerequisites.ps1` — تنزيل متطلبات Windows والتحقق من توقيع Microsoft.
- `.github/workflows/build-windows.yml` — بناء وفحص Windows عبر GitHub Actions.

## التوثيق والاختبارات

- `docs/IMPLEMENTATION_SCOPE_AR.md` — النطاق والاستبعادات المعتمدة.
- `docs/BUILD_GUIDE_AR.md` — تعليمات بناء EXE وSetup.
- `docs/TEST_RESULTS_AR.md` — نتائج الاختبارات والحدود الحالية.
- `THIRD_PARTY_NOTICES.md` — مصادر المراجعة والتراخيص.
- `tests/test_workflows.py` — اختبارات العمليات الأساسية.

## حالة الملفات

هذا مشروع تأسيسي جديد منفصل؛ لم يتم استبدال ملفات أو حذف ملفات من أرشيفات Notah أو Bakry أو المشاريع المرجعية. تم إنشاء ملفات جديدة للبغدادي، ونقل ملفات Cairo الأربعة التي طلب المستخدم أخذها من Bakry.

## رسالة Commit مقترحة

`feat: تأسيس نظام معرض البغدادي المحلي مع SQLite وواجهة عربية وتجهيز Windows EXE`


## Windows 7 Legacy
- جديد: `.github/workflows/build-windows7.yml` لبناء x86 وx64 بصورة مستقلة.
- جديد: `desktop/BaghdadiMobileERP-Windows7.spec` إعداد PyInstaller منفصل.
- جديد: `desktop/requirements-windows7.txt` اعتماديات Python 3.8.10.
- جديد: `installer/BaghdadiSetup-Windows7.iss` مثبت Legacy مع مجلد تشغيل مخفي.
- مستبدل: `backend/api.py` لإزالة اعتماد Python 3.9 `str.removeprefix`.
