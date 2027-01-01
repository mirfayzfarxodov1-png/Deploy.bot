# BotMakon 3.0

## AI va Python

- Saytda tavsifni yozib “AI bilan yaratish” tugmasini bosing. Kalitsiz Qwen Coder brauzerda taxminan 650 MB yuklaydi. Model, internet va xotira kerak. /build so‘rovi bilan faqat tahrirga tanlangan kod va sinov xabari serverga uzatiladi.
- GROQ_API_KEY Render sirlariga qo‘shilsa, Telegram /ai hamda kirgan foydalanuvchilar uchun sayt Groq orqali yangi Python kodi yaratadi. Tavsif Groq ga yuboriladi. Sirlarni yozmang. GROQ_MODEL standart qiymati openai/gpt-oss-120b. Tashqi xizmat kvota va tariflarini operator boshqaradi. Dastur bir foydalanuvchiga 5 daqiqada 3 so‘rov, jarayon bo‘yicha soatiga 20 ta so‘rov bilan chegaralangan. Yangi PostgreSQL bazasi uchun bir marta maxfiy ma’lumotsiz qisqa generatsiya tekshiruvi bajariladi.
- Mustaqil Python rejimi AI yozgan matnni ko‘rish va yuklash uchun. Uni avtomatik ishga tushirmang. Kodni tekshiring. Kerak bo‘lsa alohida muhitda pyTelegramBotAPI o‘rnating.
- Platformadagi Python rejimida reply(text, state) matn qaytaradi. BUTTONS — ixtiyoriy tugmalar ro‘yxati. Bir foydalanuvchining state lug‘ati 8 KB gacha, /reset bilan tozalanadi. Statik javoblardan tashqari dasturlar pydantic-monty muhitida alohida workerda ishlaydi. Tashqi ulanish, fayllar va istalgan paketlarni o‘rnatish yo‘q. Tayyor telebot yoki aiogram botining faqat sodda matnli handlerlari moslashtiriladi. Asl dasturning barcha ishlari ko‘chmaydi. Avval shaxsiy test botida sinang.
- Kod hajmi 64 KB va 410 qator. Telegramda /deploy orqali fayl yuklanadi. Ichiga token yozilmasin. Oldingi ma’lumot, kanal sozlamalari, adminlar va suhbat holati oddiy yangilashda qoladi. .bm zaxiraga admin va obuna huquqlari kirmaydi, yangi bazaga ko‘chganda ularni qayta sozlang.
- Botlarim → Admin panel yoki ulangan botda /admin. Egasi /admin_add ID va /admin_del ID orqali katalog menejerlarini belgilaydi. /kanal @kanal va /kanal_del @kanal bilan 4 tagacha ochiq kanal ulanadi. Har bir kanalda bot administrator bo‘lishi kerak. A’zolik tekshirilmasa xizmat ochilmaydi. Foydalanuvchi /tekshir orqali qayta tekshiradi.
- Mustaqil ZIP doim controls.py faylini o‘z ichiga oladi. Dinamik kod uchun runtime.py va requirements.txt ham qo‘shiladi. Alohida AI .py natijasi bilan ZIP loyihasini farqlang.


O‘zbekcha Telegram bot yaratish xizmati va veb-ustaxona. Bir FastAPI web service barcha botlar uchun Telegram webhooklarini qabul qiladi. Foydalanuvchi kodi erkin Python sifatida bajarilmaydi. Qo‘llanadigan shaklni namuna.py da ko‘ring.

## Ustaxona

- 10 ta shablondan birini tanlang, Python kodini tahrirlang va brauzerda sinang. Shaxsiy qoralamalar shu brauzerda saqlanadi. Maxfiy qiymatlarni yozmang.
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

Statik formatda bitta reply(text) funksiyasi, if text == "buyruq" va satr qaytaruvchi return qatorlari. /start va yakuniy javob shart. Import, tashqi kutubxonalar, arbitrary code, arxivlar qo‘llanmaydi. Server fayllarni ishga tushirmasdan sintaksis daraxti orqali tekshiradi. 64 KB, 410 qator, har bir egaga 5 bot. Shaxsiy chatlar uchun. Bir botga 2000 katalog yozuvi, har foydalanuvchiga 200 saqlangan matn.

Bu sinov xizmati. Ommaviy foydalanishdan avval alohida moderatsiya, tarmoq bo‘yicha cheklovlar, maxfiylik tartibi, avtomatik zaxiralash va monitoringni sozlang. Tokenlar shifrlanadi, katalog va yozuvlar bazada ochiq. Takroriy webhooklar filtrlanadi, yuborish xatosida javob yo‘qolishi mumkin. Tashqi dasturlardagi eski ma’lumotlar avtomatik import qilinmaydi.

## Mahalliy sinov

Python 3.12. Windows uchun Start.cmd. Boshqa tizimlarda pip install -r requirements.txt, so‘ng python app.py. Tokensiz http://127.0.0.1:8000 manzilida muharrir ishlaydi. Sinovlar python -m unittest -v orqali alohida xotiradagi SQLite bilan ishlaydi. Telegram testlari taqlid qilingan. Jonli webhook uchun HTTPS PUBLIC_URL, 32 belgidan uzun tasodifiy DATA_KEY, BOT_TOKEN va doimiy DATABASE_URL kerak. Bitta worker ishlating.

## AI suhbat 2.3

AI suhbat paneli so‘nggi 16 xabar va tanlangan versiyaning asosiy kodini modelga beradi. Saytda Telegram orqali kirgan foydalanuvchining suhbatlari, kod versiyalari va qoralamalari bazada shifrlangan holda saqlanadi. Har bir hisobga 500 ta suhbat, har bir suhbatga 4 MB ajratilgan. Mehmon tarixi shu brauzerda saqlanadi. Telefon menyusidan Suhbatlar bo‘limini oching. Bir vaqtda ikki qurilmada tahrir bo‘lsa, alohida nusxa yaratiladi. Asosiy AI kodi reply.py yoki bot.py da. Mustaqil kod avtomatik bajarilmaydi. Telegramda /ai orqali yozing, /kod bilan ko‘ring, /fayllar bilan ZIP oling, /ulash dan keyingina token yuboring. Telegramda faol suhbat 30 daqiqadan so‘ng yopiladi. /tarix orqali davom ettiring. Server chat limiti foydalanuvchiga 5 daqiqada 6 so‘rov. Bir martalik integratsiya sinovi ikki xil bot va bitta tahrirni tekshiradi.


## Telegram va Mini App

- /app yoki BotMakon menyu tugmasi Mini App’ni ochadi. Telegramdan kelgan imzo va auth_date serverda tekshiriladi. Oddiy saytda /panel bilan kiring.
- /ideas ro‘yxatidan /bot_3 ni tanlab /ai_3 bilan tahrirlang. /ai yangi suhbat boshlaydi. /mustaqil orqali alohida Python bot buyurtma qiling. /versiyalar, /v_1, /kod va /fayllar tanlangan versiya bilan ishlaydi.
- Telegram va sayt bir hisobning umumiy suhbatlarini ochadi. Suhbat nusxasini olish tugmasi xabarlar va kodlarni JSON fayliga yozadi. Uni shaxsiy saqlang. Fayldan tiklash yangi nusxa ochadi. ZIP faqat loyihani saqlaydi.
- AI yozgan BotMakon kodi cheklangan Python muhitida tekshiriladi. Mustaqil loyihada faqat sintaksis va sozlamalar tekshiriladi. Tekshiruv muvaffaqiyatsiz bo‘lsa, limit doirasida bir marta tuzatish so‘raladi.
- Do‘kon va Restoranda PRODUCTS, Navbatda SERVICES, Kinoda FILMS qiymatlarini almashtiring. /tasdiq egasiga so‘rovni va Telegram ID ni jo‘natadi. /bekor yuborishni bekor qiladi. Buyurtmalar avtomatik to‘lanmaydi. Navbat vaqtini xizmat egasi tasdiqlaydi.
- Ma’lumotlarni tiklash uchun bazadan tashqari DATA_KEY ni ham shaxsiy va xavfsiz saqlang. Bepul baza muddati tugashidan oldin zaxira yarating.

## BotMakon Studio 3.0

10 ta shablon uchun ZIP tarkibida ikkita turdagi Python kodi bor.

- reply.py aynan tanlangan botning mantiqini bajaradi. Serverda ajratilgan muhit uchun 64 KB va 410 qator chegarasi saqlanadi.
- telegram_api ichidagi umumiy modullar Telegram obyektlarini tekshiradi va JSON so‘rovlarini tuzadi. Python modullari ZIP yaratilganda sdk_export.py yordamida yig‘iladi. 432 model va 194 metod sxemasi aiogram 3.34.0 dan olindi. Litsenziya aiogram-LICENSE.txt ichida, ZIP ichida ham mavjud. Protokolni qayta yig‘ish uchun aiogram 3.34.0 o‘rnatilgan paket papkasini python protocol_build.py ga argument qilib bering.
- AI agent 16 ta oldingi xabar va tanlangan kod bilan ishlaydi. Berilgan sinovlarni BotMakon muhitida bajaradi va muvaffaqiyatsizlikda bir marta tuzatishga urinadi. Mustaqil Python kodi serverda bajarilmaydi. Katta loyihani joylashdan oldin tekshiring.

## Ma’lumotlarni ko‘chirish va tiklash

1. Render web xizmatidagi DATA_KEY qiymatini o‘zgartirmang. Alohida ishonchli parol omborida saqlang. Bu kalitsiz tokenlar va suhbatlarni o‘qish imkonsiz.
2. Har bir ishga tushishda va xizmat faol bo‘lganda tekshiruv bor. Ma’lumot o‘zgarsa 5 daqiqalik siklda yangi nusxa olinadi. /zaxira orqali oxirgi muvaffaqiyatli yozuvni ko‘ring. Oxirgi nusxa bir soatdan eski bo‘lsa, UTC kuniga mos 7 ta navbatma-navbat yangilanadigan joydan biriga nusxa yoziladi. Kun ichida faqat so‘nggi nusxa qoladi. Nusxalar siqiladi, shifrlanadi va o‘qib tekshiriladi. Xizmat uxlagan vaqtda fon vazifasi ishlamaydi. /healthz dagi backup.verified_at oxirgi tekshirilgan Unix vaqtini ko‘rsatadi.
3. Mustaqil zaxira uchun BACKUP_DATABASE_URL ni faqat zaxiraga ajratilgan boshqa PostgreSQL loyihasining TLS bilan himoyalangan bevosita ulanishiga sozlang. Bu qiymat bo‘lmasa nusxalar ayni bazada qoladi. Baza o‘chsa yoki muddati tugasa, shu nusxalar ham yo‘qoladi. Yetarlicha bo‘sh joy qoldiring.
4. 2.4 yoki yangiroq server faol bo‘lganda, eski DATABASE_URL ni saqlab, bo‘sh Neon loyihasining bevosita TLS ulanishini NEON_DATABASE_URL sifatida qo‘shing. Yangi versiya eski so‘rovlarni kutadi, jadvallardan nusxa oladi, har satrni va shifrlangan maydonlarni qayta o‘qib solishtiradi. Boshqa ma’lumot bor manzilga ko‘chirmaydi. Handover davomida qayta yuborish so‘ralishi mumkin. Tasdiqdan so‘ng eski nusxaga yozish to‘xtaydi. Birinchi ko‘chirish tugagach yangi server ishga tushish uchun eski bazaga ulanmaydi. Eski manzil o‘zi bilan almashtirilmasin.
5. Ko‘chirishda /healthz dagi migrated va backup.external, Render logidagi Migration verified va Encrypted snapshot verified xabarlarini tekshiring. Eski bazani avtomatik o‘chirish yo‘q.
6. Tiklash uchun BACKUP_DATABASE_URL, DATA_KEY va bo‘sh RECOVERY_DATABASE_URL bilan python recovery.py ni ishlating. Amaldagi ma’lumotni qayta yozmaydi. Alohida tiklangan nusxani tekshirib, keyin NEON_DATABASE_URL ni o‘zgartiring.
