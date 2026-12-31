"""Shared catalog for Telegram, the studio, and offline projects."""
import json
import re

# title, first menu item and answer, second menu item and answer
DATA = """
#Kino va media
Anime|🌙 Janrlar|Fantastika, sarguzasht, komediya yoki drama. /find orqali janr yoki nomni yozing.|🎬 Qismlar|Anime nomi va qism raqamini yozing. Masalan, /find 1-qism
Kino|🎞 Film topish|Filmni sarlavhasi bilan qidiring. Masalan, /find sayohat|🍿 Kechki tanlov|Bir filmni tasodifiy tanlash uchun /random ni bosing.
Serial|📺 Mavsumlar|Mavsum bo‘yicha tanlang. Masalan, /find 2-mavsum|🔖 Davom ettirish|To‘xtagan joyingizni /save Serial 4-qism deb belgilang. /list bilan qayting.
Multfilm|🧸 Yosh bo‘yicha|Kichkintoylar uchun /find 3+ yoki /find 6+ deb qidiring.|🌛 Uyqu oldidan|Qisqa multfilmlar uchun /find qisqa ni yuboring.
Musiqa|🎧 Kayfiyat|Katalogda /find sokin yoki /find raqs orqali kuy izlang.|💿 Pleylist|Sevimli qo‘shiq nomini /save bilan saqlang, /list bilan ko‘ring.
Podkast|🎙 Suhbatlar|Mehmon yoki mavzu bo‘yicha /find orqali izlang.|⏱ Vaqt belgisi|Keyinroq davom etish uchun /save 12:35 va suhbat nomini yozing.
Audiokitob|📚 Mualliflar|Adib ismini /find dan keyin kiriting.|🎧 Boblar|Bob bo‘yicha /find 1-bob deb qidiring.
Treyler|🎥 Premyera|Kutilayotgan filmlar uchun /find tez kunda ni yuboring.|📅 Sanalar|Oy nomi bilan izlang. Masalan, /find mart
Manga|📖 O‘qish|Manga nomi yoki bo‘limi uchun /find ni ishlating.|🔖 Xatcho‘p|O‘qigan sahifangizni /save 27-bet ko‘rinishida saqlang.
Fotogalereya|🌄 Albomlar|Portret, tabiat va ko‘cha albomlarini /find bilan izlang.|📸 Surat olish|Obyektni kadr markazidan biroz suring. Yorug‘lik yon tomondan tushsin.
#Savdo
Do‘kon|🛍 Mahsulotlar|Mahsulotni /katalog dan tanlang. Tavsif va narxni olish uchun nomini yuboring.|🛒 Buyurtma|/xabar orqali mahsulot nomi, miqdor va rangni sotuvchiga yuboring. Tasdiqni kuting.
Kiyim|👕 O‘lchamlar|Eng mos kiyimingizning eni va uzunligini o‘lchab, model jadvali bilan solishtiring.|🎨 Rang tanlash|Model va kerakli rangni /xabar bilan yuboring.
Poyabzal|👟 Razmer|Oyoq uzunligini santimetrda o‘lchang va brend jadvali bilan solishtiring.|📦 Mavjudlik|/xabar orqali model va o‘lchamni so‘rang.
Elektronika|💻 Qurilmalar|Telefon, noutbuk yoki aksessuarni /find bilan izlang.|⚖ Taqqoslash|Ikki model nomi va siz uchun eng muhim xususiyatni /xabar bilan yuboring.
Gul do‘koni|💐 Guldastalar|Tadbir bo‘yicha /find tug‘ilgan kun yoki /find to‘y deb yozing.|💌 Tabrik|/xabar orqali gul turi, sana va tabrik matnini yuboring.
Kitob do‘koni|📕 Kitob izlash|/find bilan asar yoki yozuvchi nomini kiriting.|📚 Band qilish|Kitob nomi, til va nusxalar sonini /xabar orqali yuboring.
Mebel|🛋 Xonalar|Mehmonxona, oshxona va yotoqxona mebellarini /find bilan izlang.|📐 O‘lchov|Kenglik, balandlik va chuqurlikni santimetrda /xabar bilan yuboring.
Sovg‘alar|🎁 G‘oyalar|Qiziqishlar bo‘yicha qidiring. Masalan, /find sport|🎀 Qadoqlash|Sovg‘a, rang va tabrik yozuvini /xabar orqali kelishing.
Avto ehtiyot qismlar|🚗 Model|/find orqali marka va modelni qidiring.|🔧 Detal so‘rash|Mashina yili, modeli va detal nomini /xabar orqali yuboring.
Qo‘l mehnati|🧶 Ishlar|Naqsh, material va rangni katalogda ko‘ring.|✂ Maxsus buyurtma|/xabar bilan g‘oyangiz, o‘lcham va tayyor bo‘lish sanasini yozing.
#Ta’lim
Ingliz tili|🇬🇧 Kun iborasi|Could you say that again? — Yana bir marta ayta olasizmi?|✍ Mashq|I learn every day gapini savolga aylantiring. Javob — Do I learn every day?
Matematika|➗ Kasrlar|1/3 + 1/6 = 2/6 + 1/6 = 1/2. Avval umumiy maxraj toping.|🧩 Misol|3/4 dan 1/8 ni ayiring. Tekshirish — 6/8 − 1/8 = 5/8.
Tarix|🗺 Davrlar|Qadimgi dunyo, o‘rta asrlar va yangi davr mavzularini /find bilan izlang.|📝 Takrorlash|Bir voqeani sana, sabab va natija bilan uch qatorda yozib ko‘ring.
Test|❓ Savol|4 ta kitobning har biri 5 ming so‘m. Jami qancha? Javobni o‘ylab ko‘ring.|✅ Javob|4 × 5 000 = 20 000 so‘m.
Python darslari|🐍 Birinchi kod|print("Salom, dunyo!") yozuvi ekranga salom chiqaradi.|🧪 Mashq|ism = "Ali" deb yozing. Keyingi qatorda print(ism.upper()) ni sinang.
Rus tili|💬 Salomlashish|Доброе утро — Xayrli tong. До встречи — Ko‘rishguncha.|📖 So‘zlar|Книга — kitob, город — shahar, друг — do‘st.
Yapon tili|🗾 Salom|こんにちは (konnichiwa) — salom. ありがとう (arigatō) — rahmat.|🔢 Sonlar|一 ichi — bir, 二 ni — ikki, 三 san — uch.
Geografiya|🌍 Poytaxtlar|O‘zbekiston — Toshkent. Yaponiya — Tokio. Italiya — Rim.|🧭 Amaliyot|Xaritadan uch mamlakatni toping va har biriga qo‘shni davlatni ayting.
Shaxmat|♟ Debyut|Markazni nazorat qiling, ot va fillarni rivojlantiring, shohni himoyalang.|♞ Taktika|Vilka — bitta dona bilan ikki yoki undan ko‘p nishonga hujum.
O‘quv markazi|🎓 Kurslar|/katalog orqali fanlarni ko‘ring va kerakli fan nomini yuboring.|📋 Ro‘yxat|Kurs nomi, hozirgi darajangiz va qulay vaqtni /xabar bilan yuboring.
#Taomlar
Restoran|🍽 Menyu|Taomlar ro‘yxati uchun /katalog ni yuboring. Narxni taom nomi bilan ko‘ring.|🪑 Stol band qilish|Sana, vaqt va kishilar sonini /xabar bilan yuboring. Band qilishni restoran tasdiqlaydi.
Osh markazi|🍚 Osh turlari|Osh turi va porsiya bo‘yicha /find dan foydalaning.|🥗 Porsiya|Porsiyalar soni, salat va olib ketish vaqtini /xabar bilan yuboring.
Pitsa|🍕 Pitsalar|Pitsalarni /katalog orqali tanlang.|🧀 Qo‘shimchalar|/xabar orqali pitsa nomi, diametri va qo‘shimchalarni yozing.
Qahvaxona|☕ Qahva|Espresso, latte va kapuchino orasidan /find bilan izlang.|🧊 Muzli ichimlik|Ichimlik turi, hajm va kerakli muz miqdorini /xabar bilan yozing.
Qandolat|🎂 Tortlar|/find orqali bayram mavzusi yoki ta’mni qidiring.|🧁 Bezak|/xabar bilan tort vazni, ustiga yozuv va kerakli sanani yuboring.
Retseptlar|🥣 Nonushta|Suli yormasiga yogurt, olma bo‘laklari va dolchin qo‘shing.|🍅 Salat|Pomidor va bodringni to‘g‘rang. Ko‘kat va zaytun yog‘i bilan aralashtiring.
Fastfud|🍔 Kombolar|Mavjud to‘plamlar uchun /find kombo ni ishlating.|🍟 Tanlov|/xabar orqali kombo nomi, sous va ichimlikni yozing.
Novvoyxona|🥖 Nonlar|Non turi bo‘yicha /katalog ni oching.|🥨 Oldindan buyurtma|Non turi, soni va olib ketish vaqtini /xabar bilan jo‘nating.
Meva bozori|🍎 Mavsum|Mavjud mevalarni /katalog orqali tekshiring.|🍇 Savat|/xabar bilan meva nomlarini va har biridan necha kilo kerakligini yozing.
Muzqaymoq|🍨 Ta’mlar|/find yordamida shokolad, meva yoki vanilni qidiring.|🍦 Aralashma|Ta’mlar, sharchalar soni va toppingni /xabar bilan yuboring.
#Xizmatlar
Usta|🧰 Usta topish|/find dan keyin kerakli xizmatni yozing. Masalan, /find santexnik|🔨 Buyurtma|/xabar orqali ish turi, tuman va qulay vaqtni kiriting.
Sartarosh|💈 Uslublar|Soch turmagi namunalarini katalogdan toping.|✂ Navbat|Usta ismi, xizmat va bo‘sh vaqtingizni /xabar bilan yozing.
Avtoservis|🛠 Xizmatlar|Diagnostika va ta’mir bo‘yicha /katalog ni ko‘ring.|🚙 Qabul|Model, yil, muammo va qulay sanani /xabar orqali yuboring.
Tozalash|🧹 Paketlar|/find orqali kundalik yoki umumiy tozalashni izlang.|🪟 Hisob so‘rash|Maydon, xonalar soni va tozalash turini /xabar bilan yozing.
Fotograf|📷 Portfolio|/find bilan studiya, to‘y va portret ishlarini izlang.|🗓 Suratga olish|/xabar bilan tadbir, sana, shahar va davomiylikni ayting.
Tikuvchi|🪡 Tikish|Kiyim modeli va mato turini katalogdan tanlang.|🧵 Ta’mirlash|Qisqartirish yoki moslash ishlarini /xabar bilan so‘rang.
Bosmaxona|🖨 Chop etish|Format, qog‘oz va rang variantlarini katalogdan ko‘ring.|📄 Narx so‘rash|/xabar orqali format, bet, nusxa soni va muqova turini kiriting.
Kuryer|🚲 Yetkazish|Hududlarni /find orqali qidiring.|📍 Yo‘nalish|Jo‘natish va olish tumanlari, yuk vazni va vaqtni /xabar orqali yuboring.
Kompyuter ustasi|🖥 Diagnostika|Model, tizim va xato qachon chiqishini yozib oling.|🧑‍💻 Yordam|Muammoni /xabar bilan tasvirlang. Parol yoki kirish kodlarini yubormang.
FAQ|💡 Savollar|Savolingizdan bitta asosiy so‘zni /find bilan izlang.|💬 Operator|Javob topilmasa, /xabar orqali savolingizni bot egasiga qoldiring.
#Sayohat
Mehmonxona|🏨 Xonalar|Bir va ikki kishilik xonalarni /find bilan izlang.|🛎 Bron|Kirish va chiqish sanalari, mehmonlar sonini /xabar orqali yuboring.
Buxoro sayri|🕌 Yo‘nalish|Sayrni Labi Hovuzdan boshlab savdo toqlari orqali Poyi Kalonga boring.|📸 Kadr|Me’moriy naqshlarni yaqin planda va maydonni keng planda oling.
Samarqand sayri|🌆 Shaharda|Registon va Bibixonimni bir sayrga, Shohi Zindani boshqa vaqtga rejalang.|📍 Gid|Sana, sayr tili va guruh hajmini /xabar bilan jo‘nating.
Toshkent sayri|🚇 Metro|Yo‘nalish tuzish uchun boshlanish va yakun bekatlaridan ro‘yxat qiling.|🌳 Sayr|/find bilan bog‘lar, muzeylar yoki maydonlarni qidiring.
Gid|🗣 Tillar|Ekskursiyani til bo‘yicha toping. Masalan, /find o‘zbek|👣 Ekskursiya|Shahar, qiziqish va sayr vaqtini /xabar orqali ayting.
Avto ijara|🚘 Avtopark|Model yoki uzatma bo‘yicha /find orqali izlang.|🔑 Ijara|Model, olish va qaytarish kunlarini /xabar bilan yuboring.
Sayohat sumkasi|🎒 Ro‘yxat|Hujjat, zaryadlovchi, zarur kiyimlar va suv idishini tekshiring.|🧳 Qayd|/save bilan alohida kerakli buyumni yozib qo‘ying. /list bilan tekshiring.
Muzey|🏛 Zallar|/katalog orqali ekspozitsiyalarni toping.|🖼 Eksponat|Eksponat raqamini /find dan keyin yozing.
Velosayr|🚴 Marshrut|Masofa va hudud bo‘yicha katalogdan sayr tanlang.|🎒 Tayyorlanish|Yo‘l oldidan shina, chiroqlar va tormozlarni tekshiring.
Dam olish maskani|🏡 Uylar|Sig‘im bo‘yicha qidiring. Masalan, /find 6 kishi|🌲 Sana|Kelish kuni, tunlar va mehmonlar sonini /xabar bilan yuboring.
#Ijod
Dizayner|🎨 Portfolio|Logotip, banner va interfeys ishlarini /find bilan qidiring.|🖌 Brif|Brend, auditoriya, uslub va kerakli formatni /xabar orqali jo‘nating.
Videomontaj|🎞 Ishlar|Rolik, intervyu va qisqa video namunalarini katalogdan tanlang.|✂ Montaj|/xabar bilan xom video hajmi, maqsad va muddatni ayting.
Blog|✏ Mavzular|/find orqali rukn yoki maqola nomini yozing.|💬 Taklif|Keyingi maqola uchun savolni /xabar orqali yuboring.
She’riyat|🪶 Satrlar|Derazamda tong yorishar, hovlim uzra nur suzar.|📜 Mashq|Bir manzarani uchta tovush va ikki rang yordamida tasvirlang.
Rasm chizish|✏ Eskiz|Bitta buyumni aylana va to‘rtburchaklardan boshlab chizing.|🌗 Soya|Yorug‘lik yo‘nalishini belgilang va uch xil tusda hajm yarating.
Gitara|🎸 Akkordlar|Am, C, G va Em akkordlarini sekin almashib chaling.|🎼 Ritm|To‘rtgacha sanab, avval har bir sanoqda bir marta pastga chaling.
Yozuvchi|📓 Syujet|Qahramon eski xaritani topadi. Xaritada o‘z uyi yo‘q.|🖋 Qahramon|Qahramon nimani xohlaydi va undan nima yashirilgan? Javobni /save bilan yozing.
Interyer|🪴 Ranglar|Asosiy neytral rang, unga mos ikkinchi tus va bitta urg‘u rang tanlang.|🛋 Reja|Xona o‘lchami, yorug‘lik manbai va kerakli mebel ro‘yxatini yozing.
Kontent reja|📆 Hafta|Dushanba — maslahat, chorshanba — jarayon, juma — savol-javob.|📹 Video|Birinchi kadrda muammoni ko‘rsating, keyin yechimni amalda namoyish qiling.
Logotip|🔷 Uslub|So‘z belgisi, monogramma va tasvirli belgini taqqoslang.|📝 Topshiriq|Brend nomi, qadriyatlari va yoqtirgan ranglarni /xabar bilan yuboring.
#O‘yinlar
Viktorina|❔ Savol|Qaysi son 3 ga ham, 4 ga ham qoldiqsiz bo‘linadi — 8, 12 yoki 18?|🏆 Tekshirish|12. Chunki 12 ÷ 3 = 4 va 12 ÷ 4 = 3.
Topishmoq|🧠 Topishmoq|Varaqlari bor, daraxt emas. Hikoya qiladi, og‘zi yo‘q. Bu nima?|🔍 Yechim|Kitob! Do‘stingizga ham aytib ko‘ring.
So‘z zanjiri|🔤 Qoida|Oldingi so‘zning oxirgi harfi bilan yangi so‘z ayting.|🎲 Boshlash|Olma → anor → romol. Endi L harfidan davom eting.
Kibersport|🎮 Turnirlar|Jamoaviy musobaqalarni /katalog dan toping.|🥇 Jamoa|Jamoa nomi, yo‘nalish va ishtirokchilar sonini /xabar bilan yuboring.
O‘yin studiyasi|🕹 Loyihalar|O‘yinlarni janr yoki platforma bo‘yicha /find bilan izlang.|🐞 Xato|Qurilma, versiya va xatoni takrorlash bosqichlarini /xabar bilan yozing.
Mantiq|🧩 Masala|Bir oilada ikki ota va ikki o‘g‘il bor. Ular uch kishi bo‘lishi mumkinmi?|💡 Izoh|Ha. Bobo, ota va o‘g‘il. Ota bir vaqtning o‘zida boboning o‘g‘li.
Kubik|🎲 Qoida|Katalogga 1 dan 6 gacha raqamlar qo‘shing. Har yurishda /random bosing.|🏁 Marra|Birinchi bo‘lib jami 20 ochko yig‘gan o‘yinchi yutadi.
Kvest|🗝 Vazifa|Xonadan ko‘k buyum, yumaloq buyum va ism yozilgan narsani toping.|🚪 Keyingi bosqich|Uch buyum qatnashgan bitta kulgili hikoya tuzing.
Xotira|🧠 Eslang|Olma, ruchka, bulut, dengiz, chiroq. Ro‘yxatni bir marta o‘qing.|🔎 Tekshiruv|Yuqoriga qaramay uchinchi so‘zni ayting. Javob — bulut.
Dasturlash o‘yini|🤖 Robot|Robot oldinga ikki qadam yurdi va o‘ngga burildi. Yana bir qadam yurdi.|📍 Natija|Robot boshlanish nuqtasidan 2 qadam oldinda va 1 qadam o‘ngda.
#Rejalar
Kundalik|📔 Bugun|Bugungi eng yaxshi voqeani /save bilan bir gapda yozing.|🌙 Yakun|/list orqali qaydlarga qayting. Keraksiz yozuvni /forget bilan olib tashlang.
Vazifalar|✅ Vazifa|/save orqali bir vazifani yozing. Masalan, /save Kitob olish|☑ Bajarildi|Bajargan ishingizni /forget Kitob olish bilan o‘chiring.
Hafta rejasi|🗓 Dushanba|Haftaning uch muhim maqsadini alohida /save bilan yozing.|📋 Yakshanba|/list ni ko‘rib chiqing va tugagan ishlarni /forget orqali belgilang.
Xarid ro‘yxati|🛒 Qo‘shish|/save Sut 1 litr deb yozing. Har mahsulotni alohida saqlang.|🧾 Xaridlar|/list bilan tekshiring va olingan mahsulotni /forget Sut 1 litr bilan olib tashlang.
Til lug‘ati|📖 Kartochka|/save sky — osmon deb yangi so‘z kiriting.|🔄 Takrorlash|/list ni oching va har bir so‘z bilan gap tuzing.
Kitobxon|📚 O‘qish|/save orqali kitob nomi va keyingi betni saqlang.|📝 Xulosa|Asardagi bitta savol, bitta javob va bir iqtibosni yozing.
G‘oyalar|💭 Yangi g‘oya|/save orqali fikrni muammo va yechim tarzida yozing.|🎯 Saralash|/list dan bir kunda sinab ko‘radigan g‘oyani tanlang.
Imtihon|📒 Tayyorgarlik|Mavzularni /save bilan kiriting, keyin /list orqali tartiblang.|⏳ Takrorlash|Bitta mavzuga 20 daqiqa ajrating. Kitobni yopib, 3 savolga javob bering.
Tadbir|🎉 Dastur|Dastur bandlarini katalogdan toping. /find bilan vaqt bo‘yicha qidiring.|📩 Qatnashish|/xabar bilan tadbir nomi va qatnashchilar sonini yuboring.
Uchrashuv|📌 Kun tartibi|Maqsad, muhokama savollari va kutilgan qarorni yozing.|📝 Bayonnoma|Har bir qarorni mas’ul va muddat bilan /save ga kiriting.
#Hamjamiyat
Ish o‘rinlari|💼 Vakansiyalar|Soha yoki shaharni /find orqali qidiring.|📨 Murojaat|Lavozim va ko‘nikmalaringizni /xabar bilan qisqacha yuboring.
Mahalla|🏘 E’lonlar|Mahalla yangiliklarini /katalog da ko‘ring.|📣 Taklif|Umumiy hududni yaxshilash g‘oyasini /xabar bilan yuboring.
Sport klubi|⚽ Mashg‘ulotlar|Sport turi va guruhlarni /find bilan qidiring.|🏅 A’zolik|Guruh nomi va qulay vaqtni /xabar orqali qoldiring.
Futbol|🥅 Uchrashuvlar|Jamoa nomi bilan /find orqali jadvalni toping.|📋 Tarkib|/xabar bilan o‘ynashni istagan pozitsiyangiz va jamoani yozing.
Ko‘ngillilar|🤝 Loyihalar|Yo‘nalish bo‘yicha /find orqali tashabbus toping.|🌱 Qo‘shilish|Qaysi ishda va qachon yordam bera olishingizni /xabar bilan yozing.
Kutubxona|📚 Fond|Muallif yoki asar nomini /find orqali izlang.|📖 So‘rov|/xabar orqali asar nomi va nashr tilini yuboring.
Klub|🎟 Uchrashuvlar|Navbatdagi uchrashuvlarni /katalog orqali ko‘ring.|💬 Mavzu|/xabar bilan klubga yangi muhokama mavzusini taklif qiling.
Yangiliklar|📰 Ruknlar|/find orqali fan, sport yoki madaniyatni izlang.|📬 Tahririyat|Taklif yoki tuzatish uchun maqola nomini /xabar bilan yuboring.
Savol qutisi|❓ Savol berish|/xabar so‘ng savolingizni yozing. Uni bot egasi ko‘radi.|📌 Javoblar|E’lon qilingan javoblarni /find orqali izlang.
Fikrlar|⭐ Baho|/xabar orqali 1 dan 5 gacha baho va uning sababini yuboring.|🛠 Yaxshilash|Qaysi joyda qiynaldingiz va nima yordam berardi? /xabar orqali yozing.
"""
ideas=[]
for line in DATA.strip().splitlines():
    if line.startswith('#'):
        group=line[1:]
        continue
    name,a,x,b,y=line.split('|')
    ideas.append(dict(id=len(ideas)+1,group=group,name=name,buttons=[[a,x],[b,y]]))
if len(ideas)!=100 or len({i['name'] for i in ideas})!=100:
    raise RuntimeError("Expected 100 distinct templates")

def source(item):
    pairs=[('/start',f"{item['name']} botiga xush kelibsiz! 👋\nQuyidagi menyudan tanlang."),*item['buttons'],
           ('/yordam','/katalog • /find so‘z • /random\n/save matn • /list • /forget matn\n/xabar matn — bot egasiga xabar.')]
    lines=['def reply(text):']
    for k,v in pairs:
        lines.extend(['    if text == '+json.dumps(k,ensure_ascii=False)+':','        return '+json.dumps(v,ensure_ascii=False)])
    lines.append('    return "Menyudan tanlang yoki /find orqali qidiring."')
    return '\n'.join(lines)+'\n'

def search(text):
    def normalize(t):
        return re.sub("[‘’ʻʼ`']", "", t.lower())
    s=normalize(text)
    return [i for i in ideas if s in normalize(i['name']+' '+i['group'])]

# Additional category actions. Keep the original two labels for existing keyboards.
extras=[
 [('🎭 Drama','Qahramonning eng qiyin qaroriga e’tibor bering. Drama uchun /find drama'),('🚀 Fantastika','Kelajak haqidagi asarlarni /find fantastika bilan izlang.')],
 [('📦 Tanlash','Model, miqdor va rangni /save bilan qayd qiling.'),('🚚 Yetkazish','Hudud va mahsulot nomini /xabar bilan yuboring, yetkazish narxini so‘rang.')],
 [('⏱ 5 daqiqa','Bir mavzuni tanlang. 3 daqiqa o‘qing va 2 daqiqa yoddan tushuntiring.'),('📝 Takrorlash','O‘rgangan uchta tushunchani yozing. /save bilan eng qiyinini saqlang.')],
 [('🥗 Tarkibi','Taom nomini /xabar orqali yuborib, ingredientlarini so‘rang.'),('🛍 Olib ketish','Taom, porsiya soni va vaqtni /xabar bilan yuboring. Tasdiqni kuting.')],
 [('📅 Vaqt tanlash','/xabar bilan sana, qulay vaqt va kerakli xizmatni yozing.'),('🧾 Smeta','Ish hajmi va materiallarni sanab, /xabar bilan narx so‘rang.')],
 [('📍 Reja','/save bilan manzil, borish va qaytish vaqtini yozib qo‘ying.'),('🎒 Tayyorgarlik','Hujjat, chipta va zaryadlovchini tekshiring. Manzilni oflayn saqlang.')],
 [('✨ Mashq','Bir fikrni uch xil uslubda ifodalang. Eng qisqa variantini tanlang.'),('🎯 Loyiha','Natija, auditoriya va muddatni /save bilan yozib qo‘ying.')],
 [('🏁 Yangi raund','60 soniyada avvalgi natijani yaxshilab ko‘ring.'),('🏆 Natija','/save bilan ochkolarni saqlang. /list orqali oldingi natijalarni solishtiring.')],
 [('📌 Ustuvorlik','Bugun tugatadigan bitta ishni tanlang. /save bilan yozing.'),('✅ Yakun','/list ni oching. Bajarilgan bandlarni /forget matn bilan olib tashlang.')],
 [('📣 E’lon berish','Sarlavha, vaqt va tavsifni /xabar orqali admin ko‘rigiga yuboring.'),('🤝 Hamkorlik','Taklifingiz va qanday yordam berishingizni /xabar orqali ayting.')]]
legacy={}
for i in ideas:
    old=i['buttons'][:]
    additions=extras[(i['id']-1)//10]
    if i['id']==2:
        additions=[('😂 Komediya','Tavsiya — The General (1926). Baster Kitonning poyezddagi sarguzashtlari.'),('🚀 Fantastika','Tavsiya — A Trip to the Moon (1902). Oyga sayohat haqidagi qisqa film.'),('🗺 Sarguzasht','Tavsiya — The Gold Rush (1925). Alyaskada oltin izlash hikoyasi.'),('🕵️ Detektiv','Tavsiya — Sherlock Jr. (1924). Kinomexanik tushida detektivga aylanadi.')]
    if i['id']==1:
        additions=[('⚔️ Sarguzasht','/find sarguzasht orqali qidiring.'),('🌸 Romantika','/find romantika orqali qidiring.'),('🏐 Sport','/find sport orqali qidiring.'),('🪄 Fantastika','/find fantastika orqali qidiring.')]
    i['buttons'].extend([[k,v] for k,v in additions if k not in [p[0] for p in old]])
    legacy[tuple(k for k,v in old)]=additions
