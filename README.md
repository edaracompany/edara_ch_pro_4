<div align="center">
  <img src="https://via.placeholder.com/200x200/1a5276/ffffff?text=EDARA" alt="Edara Logo" width="200"/>
  
  # 📊 نظام إدارة المحاسبة - Edara
  
  [![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)](https://github.com/yourusername/edara-accounting)
  [![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
  [![Python](https://img.shields.io/badge/python-3.8+-yellow.svg)](https://www.python.org/)
  [![Django](https://img.shields.io/badge/django-4.2+-darkgreen.svg)](https://www.djangoproject.com/)
  [![Build](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/yourusername/edara-accounting)
  [![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
  
  <p align="center">
    <strong>نظام محاسبي متكامل ومبسط لإدارة المؤسسات والشركات</strong>
  </p>
  
  [التوثيق](#-التوثيق) • [المميزات](#-المميزات) • [التثبيت](#-التثبيت) • [المساهمة](#-المساهمة) • [التواصل](#-التواصل)
</div>

---

## 📋 نظرة عامة

**نظام إدارة المحاسبة** من شركة **إدارة** هو حل متكامل لإدارة الحسابات المالية للشركات والمؤسسات. يوفر النظام واجهة سهلة الاستخدام وأدوات قوية لتتبع الإيرادات والمصروفات، إدارة الفواتير، وإنشاء التقارير المالية بدقة واحترافية.

### 🎯 لماذا تختار نظام إدارة؟

- ✅ **سهولة الاستخدام** - واجهة عربية مبسطة تناسب جميع المستخدمين
- ✅ **دقة عالية** - نظام محاسبي متكامل وفق المعايير الدولية
- ✅ **مرونة** - قابل للتخصيص حسب احتياجات مؤسستك
- ✅ **أمان** - حماية بياناتك بأحدث تقنيات التشفير
- ✅ **دعم فني** - فريق متخصص لدعمك 24/7

---

## ✨ المميزات

### 📊 إدارة الحسابات
- إنشاء وإدارة شجرة الحسابات
- تتبع حركة الحسابات اليومية
- تقارير الأستاذ العام والميزانية العمومية
- قائمة الدخل والتغيرات في حقوق الملكية

### 🧾 الفواتير والمستندات
- إنشاء فواتير المبيعات والمشتريات
- إدارة أوامر الشراء والبيع
- إنشاء عروض الأسعار
- إدارة شيكات الدفع والتحصيل

### 👥 إدارة العملاء والموردين
- سجل شامل للعملاء والموردين
- تتبع المديونيات والأرصدة
- تقارير حسابات العملاء والموردين
- إدارة العقود والاتفاقيات

### 📈 التقارير المالية
- تقارير يومية وشهرية وسنوية
- تحليل النسب المالية
- تقارير المصروفات والإيرادات
- تقارير ضريبية متكاملة

### 🔐 الأمان والصلاحيات
- نظام متعدد الصلاحيات للمستخدمين
- تسجيل جميع العمليات (Audit Log)
- تشفير البيانات الحساسة
- نسخ احتياطي تلقائي

---

## 🛠️ التقنيات المستخدمة

<div align="center">
  
  ![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
  ![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
  ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
  ![Redis](https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white)
  ![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
  ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
  ![Bootstrap](https://img.shields.io/badge/Bootstrap-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
  ![Celery](https://img.shields.io/badge/Celery-37814A?style=for-the-badge&logo=celery&logoColor=white)
  
</div>

---

## 🚀 التثبيت

### المتطلبات الأساسية
- Python 3.8+
- PostgreSQL 13+
- Redis (لتشغيل المهام الخلفية)
- Git

### خطوات التثبيت

```bash
# 1. استنساخ المشروع
git clone https://github.com/yourusername/edara-accounting.git
cd edara-accounting

# 2. إنشاء بيئة افتراضية
python -m venv venv
source venv/bin/activate  # على Linux/Mac
# أو
venv\Scripts\activate  # على Windows

# 3. تثبيت التبعيات
pip install -r requirements.txt

# 4. إعداد متغيرات البيئة
cp .env.example .env
# قم بتعديل ملف .env بإعدادات قاعدة البيانات

# 5. تنفيذ الترحيلات
python manage.py migrate

# 6. إنشاء مستخدم مشرف
python manage.py createsuperuser

# 7. جمع الملفات الثابتة
python manage.py collectstatic

# 8. تشغيل الخادم
python manage.py runserver
