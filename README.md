# BILAL AI — Telegram Customer-Service Bot

بوت تيليجرام رسمي لبلال علي الكاتب (وكالة KRADLEX للحلول الرقمية) — Python 3.12 + aiogram 3 + FastAPI + PostgreSQL، مع لوحة إدارة وواجهة API موحّدة.

## 1) الملفات

```
app/
  config.py              إعدادات (كلها من متغيرات البيئة)
  db/models.py           الجداول: users, conversations, messages, services, price_packages,
                         faqs, projects, orders, bot_settings, admin_users, banned_users, broadcasts
  services/
    site_sync.py         مزامنة الأسعار/الخدمات/الأسئلة من الموقع الرسمي
    catalog.py           الكتالوج الموحّد + قائمة الأسعار + الإعدادات
    ai.py                وكيل الذكاء الاصطناعي (OpenAI-compatible) + ردود احتياطية عند الفشل
    orders.py            إنشاء الطلبات وإحصائياتها
    notifications.py     إشعار المشرفين + تحديث حالة الطلب للعميل
  bot/
    main.py              بناء الـ Dispatcher + الأوامر
    keyboards.py         كل الأزرار والقوائم
    texts.py             نصوص البوت بالعربية والإنجليزية
    handlers/            common (start/help/about/contact/services/prices/language),
                         orders (نموذج 7 خطوات + ملخص + تأكيد), admin (admin/stats/orders/broadcast/ban...),
                         chat (الذكاء الاصطناعي + حد الرسائل)
  web/
    routes_admin.py      لوحة الإدارة /admin (تسجيل دخول + كل الصفحات)
    routes_api.py        /api/catalog (المصدر الموحّد) /api/sync
    routes_public.py     / و /privacy
data/site_snapshot.json  نسخة موحّدة من خدمات وأسعار وأسئلة الموقع
tests/                   اختبارات pytest (محاكاة Telegram لا تحتاج توكن حقيقي)
```

## 2) التشغيل محلياً

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # املأ BOT_TOKEN و ADMIN_IDS و AI_API_KEY
.venv/bin/python -m app.main  # long polling (بدون Webhook)
```

ثم افتح: `http://127.0.0.1:8000/admin` (الاسم/كلمة المرور من `.env`).

## 3) الإنتاج (Webhook + PostgreSQL)

```bash
docker compose up -d --build
```

أو يدوياً:

```bash
pip install -r requirements.txt
export BOT_TOKEN=...  ADMIN_IDS=123456789  AI_API_KEY=...
export DATABASE_URL=postgresql+asyncpg://bilal:pass@localhost:5432/bilal_ai
export WEBHOOK_BASE_URL=https://your-domain.example  WEBHOOK_SECRET=long-random-secret
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- `WEBHOOK_BASE_URL` فارغ → تشغيل Long Polling.
- عنوان Webhook النهائي: `https://your-domain.example/webhook` ويُضبط تلقائياً عند الإقلاع.
- `/api/catalog` هو المصدر الموحّد للأسعار والخدمات، ويستخدمه البوت والموقع ولوحة الإدارة.
- المزامنة الدورية من الموقع كل `SITE_SYNC_INTERVAL_MINUTES` دقيقة (30 افتراضياً).

## 4) متغيرات البيئة الأساسية

| المتغير | الوصف |
|---|---|
| `BOT_TOKEN` | توكن البوت من @BotFather، يجب أن يبقى سراً |
| `ADMIN_IDS` | أرقام تيليجرام للمشرفين (مفصولة بفواصل) |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | دخول /admin |
| `SESSION_SECRET` | توقيع جلسة لوحة الإدارة |
| `DATABASE_URL` | PostgreSQL أو SQLite |
| `AI_API_KEY` / `AI_BASE_URL` / `AI_MODEL` | إعداد مزود الذكاء الاصطناعي (متوافق مع OpenAI) |
| `WEBHOOK_BASE_URL` / `WEBHOOK_SECRET` | الوضع العام للـ Webhook |
| `SITE_URL` | الموقع الرسمي لمزامنة البيانات |

## 5) الأوامر

`/start /help /services /prices /order /contact /about /cancel /language`

المشرفون: `/admin /stats /orders /broadcast /ban /unban /togglebot /setwelcome /panel`

## 6) الاختبار

```bash
.venv/bin/python -m pytest tests -q
```

يغطي: العرض من الكتالوج، تدفق الطلب بسبع خطوات وملخص وتأكيد، حفظ الطلب وإشعار المشرف، صلاحيات المشرف،
تغيير حالة الطلب، حد الرسائل، استخدام الذكاء الاصطناعي وسقوطه الآمن، مزامنة الموقع، صلاحية Webhook.
