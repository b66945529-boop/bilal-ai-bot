TEXTS = {
 "ar": {
  "welcome": """مرحباً بك في BILAL AI 👋

أنا المساعد الذكي الرسمي لبلال علي الكاتب.

أستطيع مساعدتك في التعرف على الخدمات الرقمية، والأسعار، وطلب المواقع الإلكترونية، والبرمجة، والذكاء الاصطناعي.

اختر ما تحتاج إليه من القائمة:""",
  "help": """📌 الأوامر المتاحة:

/start — بدء البوت
/help — المساعدة
/services — الخدمات
/prices — الأسعار
/order — طلب خدمة
/contact — التواصل
/about — معلومات عن بلال
/cancel — إلغاء العملية
/language — تغيير اللغة

أو اكتب سؤالك مباشرة وسأجيبك بالذكاء الاصطناعي.""",
  "contact": "📞 التواصل مع بلال:\nتيليجرام: @Dejtalf\nhttps://t.me/Dejtalf\n\nالقناة الرسمية الوحيدة هي تيليجرام.\n🌐 الموقع الرسمي: https://bilal-al-harbawi-sj.app.pally.site",
  "about": """👨‍💻 بلال علي الكاتب

مبرمج ومهتم بالتكنولوجيا والذكاء الاصطناعي وتطوير الحلول الرقمية.
يبني المواقع والأنظمة والأدوات الرقمية ويحوّل الأفكار إلى مشاريع تعمل.

🌐 الموقع الرسمي: https://bilal-al-harbawi-sj.app.pally.site
📞 التواصل: @Dejtalf""",
  "cancelled": "❌ تم إلغاء العملية. تقدر تبدأ من جديد بـ /order أو /start.",
  "order_start": "📝 راح أساعدك تقدم طلب خدمة بخطوات بسيطة، وأولها:\n\n👤 اكتب اسمك الكامل:",
  "ask_service": "🛠️ اختر الخدمة المطلوبة من القائمة، أو اكتب اسمها:",
  "ask_desc": "📝 اكتب وصف المشروع المطلوب بالتفصيل (شنو تريد، شنو الهدف، أي تفاصيل مفيدة):",
  "ask_budget": "💰 شنو ميزانيتك التقريبية بالدينار العراقي؟ (اكتب «غير محدد» إذا ما عندك رقم معين)",
  "ask_specs": "⚙️ اكتب المواصفات المطلوبة (تقنيات، ألوان، ميزات، ملاحظات) — أو اكتب «لا يوجد»:",
  "ask_deadline": "📅 شنو موعد التسليم المتوقع؟ (اكتب «مرن» أو «غير محدد» إذا ما عندك تاريخ محدد)",
  "ask_contact": "📞 اكتب معلومات التواصل الاختيارية (تيليجرام / رقم / بريد) — أو اكتب «تخطي»:",
  "confirm": "👀 راجع طلبك ثم اضغط تأكيد:",
  "saved": "✅ تم إرسال طلبك وحفظه بنجاح!\n\n🔖 رقم الطلب: #{oid}\nسيتواصل معك بلال قريباً على تيليجرام @Dejtalf.\n\nتقدر تتابع الحالة أو ترسل طلباً جديداً في أي وقت عبر /order.",
  "rate_limited": "⏳ أرسلت رسائل كثيرة بوقت قصير. انتظر ثانية وارجع اكتب.",
  "ai_think": "🤖 لحظة…",
  "err_generic": "حدث خطأ بسيط، جرب مرة أخرى.",
  "gateway": "🌐 رابط البوابة:",
  "lang_changed": "✅ تم تغيير اللغة إلى العربية.",
 },
 "en": {
  "welcome": """Welcome to BILAL AI 👋

I'm the official smart assistant of Bilal Ali Al-Katib.

I can help you with digital services, prices, website requests, programming and AI.

Pick what you need from the menu below:""",
  "help": """📌 Commands:

/start — Start the bot
/help — Help
/services — Services
/prices — Prices
/order — Request a service
/contact — Contact
/about — About Bilal
/cancel — Cancel current step
/language — Change language

Or just type your question and I'll answer with AI.""",
  "contact": "📞 Contact Bilal:\nTelegram: @Dejtalf\nhttps://t.me/Dejtalf\n\n🌐 Official website: https://bilal-al-harbawi-sj.app.pally.site",
  "about": """👨‍💻 Bilal Ali Al-Katib

Programmer passionate about technology, AI and building digital solutions.
He builds websites, systems and digital tools, turning ideas into working projects.

🌐 Official website: https://bilal-al-harbawi-sj.app.pally.site
📞 Contact: @Dejtalf""",
  "cancelled": "❌ Cancelled. Start again with /order or /start.",
  "order_start": "📝 Let's create your service request step by step.\n\n👤 Please write your full name:",
  "ask_service": "🛠️ Pick a service from the list, or type its name:",
  "ask_desc": "📝 Describe your project in detail:",
  "ask_budget": "💰 What's your approximate budget in IQD? (type «unknown» if not sure)",
  "ask_specs": "⚙️ Required specs (tech, colors, features, notes) — or type «none»:",
  "ask_deadline": "📅 Expected delivery date? (type «flexible» if unsure)",
  "ask_contact": "📞 Optional contact info (Telegram / phone / email) — or type «skip»:",
  "confirm": "👀 Review your request, then confirm:",
  "saved": "✅ Your request has been saved and sent!\n\n🔖 Order #{}",
  "rate_limited": "⏳ You're sending messages too fast. Please wait a moment.",
  "ai_think": "🤖 one sec…",
  "err_generic": "Something went wrong, please try again.",
  "lang_changed": "✅ Language changed to English.",
 },
}
def t(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["ar"]).get(key, TEXTS["ar"].get(key, key))
