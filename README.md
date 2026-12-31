# BotMakon 1.0

O‘zbekcha Telegram bot yaratish xizmati va veb-ustaxona. Bir FastAPI web service barcha botlar uchun Telegram webhooklarini qabul qiladi. Foydalanuvchi kodi erkin Python sifatida bajarilmaydi. Qo‘llanadigan shaklni namuna.py da ko‘ring.

## Ustaxona

- Kirishsiz shablon tanlang, tugma va salomlashuvni tahrirlang, brauzerda sinang. Shaxsiy qoralamalar shu brauzerda saqlanadi. Maxfiy qiymatlarni yozmang.
- Matndan yaratishda birinchi qatorga shablon nomini, keyingi qatorlarga Salom: matn va Tugma = Javob yozing. Bu aniq qoidalarga asoslangan generator.
- Kodni olish orqali mustaqil Python loyihasi yoki faqat reply.py ni oling. ZIP dagi dastur SQLite va Telegram polling bilan ishlaydi. Unga alohida bot tokeni va OWNER_ID kerak. Asosiy platforma serveridagi yozuvlar ZIP ichiga kirmaydi.
- Telegramda /ideas, /find anime, /sahifa_2, /bot_1, /yarat_1, /kod_1, /id, /bots, /panel va /help ishlaydi.
- /xabar matn funksiyasi murojaatni Telegram ID bilan bot egasiga yetkazadi. Egasi avval o‘z botiga /start yuborgan bo‘lsin. /random katalogdan bir yozuvni tanlaydi.
- Botlarim orqali yozuvlar, versiyalar, ZIP, 24 soatlik xabarlar soni va zaxirani boshqaring. Statistika xabarlarni sanaydi.
- Brauzer sinovi mahalliy yozuvlardan foydalanadi. Haqiqiy hollarda video va xabarlar Telegram orqali uzatiladi.

## Render

- render.yaml orqali Frankfurt hududida bepul web service va PostgreSQL ishlatiladi. DATABASE_URL ichki ulanishdan, DATA_KEY avtomatik yaratiladi. RENDER_EXTERNAL_URL Render tomonidan beriladi.
- Yangi bosh botni @BotFather yordamida yarating. Render → botmakon → Environment → Add Environment Variable. BOT_TOKEN qiymatiga tokenning o‘zini kiriting va Save and deploy ni bosing. Tokenni GitHub’ga, kodga yoki logga yozmang. Avvaldan boshqa webhookka ulangan bosh bot almashtirilmaydi.
- /healthz javobida storage postgres, telegram ready bo‘lishi kerak. missing_token holatida muharrir va ZIP generatoridan foydalanish mumkin. pending holatida token va avvalgi webhookni tekshiring.
- Bepul web service 15 daqiqa kiruvchi trafik bo‘lmaganda uxlaydi. Uyg‘onishda kechikish bo‘lishi mumkin. Bepul PostgreSQL 30 kun ishlaydi. Muddati tugashidan avval bazani boshqa PostgreSQL ga ko‘chiring yoki har bir bot nusxasini oling. Har doim DATA_KEY ni xavfsiz joyda alohida saqlang. Uni almashtirish eski tokenlar va nusxalarni o‘qib bo‘lmas holga keltiradi.

## Botdan foydalanish

Bosh bot bilan shaxsiy chatda /start bosing. Shablon tanlang yoki “Botni serverga chiqarish” orqali yangi bot tokeni va .py faylini yuboring. Avval ishlayotgan polling jarayonini to‘xtating. Tokenni HTTPS panelda kiritish tavsiya etiladi. Platforma admini tokenlar bilan botni boshqarishi mumkin. Telegramda token xabarini o‘chirish har doim ham amalga oshmaydi.

- /panel bir marta ishlatiladigan uch daqiqalik kod beradi. Seans bir soat amal qiladi. Server qayta ishga tushganda yangidan kiring.
- “Botlarim” orqali kodni yangilang yoki xabarlarga javob berishni to‘xtating. To‘xtatilgan bot webhooki saqlanadi. To‘liq uzish uchun BotFather orqali tokenni bekor qiling.
- Panelda botni tahrirlash uchun tanlang. Bir qadam ortga qaytish yangi versiya ochadi. So‘nggi 20 versiya saqlanadi. Shablon almashtirish katalog va /save ma’lumotlarini o‘zgartirmaydi.
- .bm nusxasi joriy kod, katalog, video identifikatorlari va yozuvlarni shifrlaydi. Token va videoning o‘zi kirmaydi. O‘sha egasi bir xil botni qayta ulab, ayni DATA_KEY bilan tiklashi mumkin. Tiklash yetishmayotgan yozuvlarni qo‘shadi va nusxadagi kodni yangi versiya sifatida ishlatadi. 20 ming yozuv yoki 5 MB dan ortiq bo‘lsa to‘liq PostgreSQL eksporti kerak.
- Bot yaratuvchisi o‘z botiga /add Nomi | Tavsif yuborishi yoki ulashish huquqi bor videoni /add Nomi izohi bilan jo‘natishi mumkin. /del Nomi orqali olib tashlanadi. Telegram fayl ID lari faqat o‘sha botda ishlaydi.
- /katalog dastlabki 50 nomni chiqaradi. /find so‘z bilan qidiring. Nomini yozib javob yoki video oling. /save matn, /forget matn va /list shaxsiy yozuvlar uchun.

## Kod va cheklovlar

Bitta reply(text) funksiyasi, if text == "buyruq" va satr qaytaruvchi return qatorlari. /start va yakuniy javob shart. Import, tashqi kutubxonalar, arbitrary code, arxivlar qo‘llanmaydi. Server fayllarni ishga tushirmasdan sintaksis daraxti orqali tekshiradi. 64 KB, 410 qator, har bir egaga 5 bot. Shaxsiy chatlar uchun. Bir botga 2000 katalog yozuvi, har foydalanuvchiga 200 saqlangan matn.

Bu sinov xizmati. Ommaviy foydalanishdan avval alohida moderatsiya, tarmoq bo‘yicha cheklovlar, maxfiylik tartibi, avtomatik zaxiralash va monitoringni sozlang. Tokenlar shifrlanadi, katalog va yozuvlar bazada ochiq. Takroriy webhooklar filtrlanadi, yuborish xatosida javob yo‘qolishi mumkin. Tashqi dasturlardagi eski ma’lumotlar avtomatik import qilinmaydi.

## Mahalliy sinov

Python 3.12. Windows uchun Start.cmd. Boshqa tizimlarda pip install -r requirements.txt, so‘ng python app.py. Tokensiz http://127.0.0.1:8000 manzilida muharrir ishlaydi. Sinovlar python -m unittest -v orqali alohida xotiradagi SQLite bilan ishlaydi. Telegram testlari taqlid qilingan. Jonli webhook uchun HTTPS PUBLIC_URL, 32 belgidan uzun tasodifiy DATA_KEY, BOT_TOKEN va doimiy DATABASE_URL kerak. Bitta worker ishlating.
