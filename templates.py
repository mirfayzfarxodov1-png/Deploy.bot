"""Ten editable programs. The website, Telegram and ZIP use the same source."""
import inspect
import re

ideas=[]
def register(title,group,intro,buttons,handler,**config):
    constants=dict(BUTTONS=buttons,TITLE=title,INTRO=intro,**config)
    code=''.join(k+' = '+repr(v)+'\n' for k,v in constants.items())
    code+='\n'+inspect.getsource(handler).replace('def '+handler.__name__+'(', 'def handle(', 1)+'\n'+inspect.getsource(reply)
    ideas.append(dict(id=len(ideas)+1,name=title,group=group,intro=intro,src=code,
                      buttons=[[k,''] for k in buttons]))

def source(item):
    return item['src']

def search(text):
    def norm(t):
        return re.sub("[‘’ʻʼ`']", "", t.lower())
    return [i for i in ideas if norm(text) in norm(i['name']+' '+i['group']+' '+i['intro'])]

def reply(text,state):
    text=text.strip()
    if text in ('/start','/yordam','/cancel','🏠 Bosh menyu','❔ Yordam'):
        state['mode']=''
        state['receipt']=''
        return TITLE+' · '+INTRO+'\n\n'+ '  ·  '.join(BUTTONS)+'\n/start — menyu, /xabar — egasiga yozish.'
    if not text or len(text)>120:
        return '1–120 belgili matn yuboring.'
    mode=state.get('mode','')
    if text in BUTTONS or text.startswith('/'):
        mode=''
        state['mode']=''
    return handle(text,state,mode)

def anime(text,s,mode):
    titles=s.get('shows',{})
    if text==BUTTONS[0]:
        s['mode']='title'
        return 'Anime nomini yozing. Masalan, Sarguzasht.'
    if mode=='title':
        if len(text)>40:return 'Nom 40 belgidan oshmasin.'
        if text not in titles and len(titles)>=18:return 'Avval bitta animeni olib tashlang.'
        s['active']=text
        titles[text]=titles.get(text,0)
        s['shows']=titles
        s['mode']=''
        return text+' · Navbatdagi qism '+str(titles[text]+1)
    if text==BUTTONS[1]:
        return '\n'.join([k+' · '+str(v)+' qism ko‘rildi' for k,v in titles.items()]) or 'Anime qo‘shing.'
    if text==BUTTONS[5]:return 'Yuklangan qismlarni /find nom bilan izlang. /katalog orqali ro‘yxatni ko‘ring.'
    key=s.get('active','')
    if key not in titles:return 'Anime tanlash tugmasini bosing.'
    if text==BUTTONS[6]:
        if titles[key]<1:return 'Hali birinchi qismni belgilamagansiz.'
        titles[key]-=1
    elif text==BUTTONS[7]:
        s['mode']='length'
        return 'Serialda jami nechta qism bor?'
    elif mode=='length':
        if not text.isdecimal() or len(text)>5 or not 1<=int(text)<=99999 or int(text)<titles[key]:return 'Jami son ko‘rilgan qismlardan kam bo‘lmasin.'
        lengths=s.get('lengths',{})
        lengths[key]=int(text)
        s['lengths']=lengths
        s['mode']=''
    elif text==BUTTONS[2]:
        if titles[key]>=s.get('lengths',{}).get(key,99999):return 'Barcha qismlarni ko‘rdingiz.'
        titles[key]+=1
    elif text==BUTTONS[3]:
        s['mode']='ep'
        return 'Oxirgi ko‘rilgan qism raqamini kiriting.'
    elif mode=='ep':
        if not text.isdecimal() or len(text)>5:return '0 dan 99999 gacha son yozing.'
        if int(text)>s.get('lengths',{}).get(key,99999):return 'Bunday qism yo‘q.'
        titles[key]=int(text)
        s['mode']=''
    elif text==BUTTONS[4]:
        titles.pop(key)
        if key in s.get('lengths',{}):s['lengths'].pop(key)
        return key+' ro‘yxatdan olib tashlandi.'
    else:return key+' · '+str(titles[key]+1)+'-qismni ko‘ring.'
    total=s.get('lengths',{}).get(key,0)
    if total and titles[key]>=total:return 'Tugatdingiz · '+key+' · '+str(total)+' qism'
    return key+' · Keyingi qism '+str(titles[key]+1)+(' · '+str(total-titles[key])+' ta qoldi' if total else '')

register('Anime','Media','Har bir serial bo‘yicha qayerda to‘xtaganingizni saqlang.',
         ['🌸 Anime tanlash','📺 Ro‘yxatim','✅ Qismni ko‘rdim','🔢 Qismni belgilash','➖ Anime olib tashlash','🎬 Qismlarni izlash','↩ Bir qism orqaga','🎯 Jami qismlar'],anime)

def movies(text,s,mode):
    if not FILMS:return 'Filmlar ro‘yxati bo‘sh. /katalog orqali yuklangan filmlarni oching.'
    seen=s.get('seen',[])
    s['saved']=[i for i in s.get('saved',[]) if 0<=i<len(FILMS)]
    if text==BUTTONS[6]:
        if 'film' not in s or not 0<=s['film']<len(FILMS):return 'Film tanlang.'
        if s['film'] in seen:seen.remove(s['film'])
        else:seen.append(s['film'])
        s['seen']=seen
        return 'Ko‘rilgan filmlar · '+str(len(seen))
    if text==BUTTONS[7]:
        options=[str(i+1)+'. '+v for i,v in enumerate(FILMS) if i not in seen]
        return '\n'.join(options) or 'Hamma filmlarni ko‘rdingiz!'
    if text==BUTTONS[0]:
        s['mode']='query'
        return 'Film nomi yoki janrini yozing. Yangi yuklanganlar uchun /find nom.'
    if text==BUTTONS[1] or text=='/random':
        n=s.get('n',0)%len(FILMS)
        s['n']=n+1
    elif text==BUTTONS[2]:
        return '\n'.join([str(i+1)+'. '+FILMS[i] for i in range(len(FILMS))])+'\nFilm raqamini yozing.'
    elif text==BUTTONS[3]:
        if 'film' not in s:return 'Avval film tanlang.'
        saved=s.get('saved',[])
        if s['film'] in saved:
            saved.remove(s['film'])
            return 'Sevimlilardan olindi.'
        saved.append(s['film'])
        s['saved']=saved
        return 'Sevimlilarga qo‘shildi.'
    elif text==BUTTONS[4]:
        return '\n'.join([FILMS[i]+' · '+s.get('stars',{}).get(str(i),'–')+'/5' for i in s.get('saved',[])]) or 'Hali film tanlanmagan.'
    elif text==BUTTONS[5]:
        if 'film' not in s:return 'Film tanlang.'
        s['mode']='stars'
        return '1 dan 5 gacha baho bering.'
    elif mode=='stars':
        if text not in ['1','2','3','4','5']:return '1–5 oralig‘ida baholang.'
        stars=s.get('stars',{})
        stars[str(s['film'])]=text
        s['stars']=stars
        s['mode']=''
        return 'Baho saqlandi · '+text+'/5'
    elif text.isdecimal() and len(text)<3 and 1<=int(text)<=len(FILMS):n=int(text)-1
    else:
        hits=[i for i in range(len(FILMS)) if text.lower().replace('/find ','') in FILMS[i].lower()]
        if not hits:return 'Film topilmadi. Janr yoki nom yozing.'
        if len(hits)>1:return '\n'.join([str(i+1)+'. '+FILMS[i] for i in hits])+'\nFilm raqamini yozing.'
        n=hits[0]
    s['film']=n
    s['mode']=''
    return '🎬 '+FILMS[n]+'\nBaho · '+s.get('stars',{}).get(str(n),'–')+'/5'

register('Kino','Media','Film qidiring, baholang va sevimlilarga qo‘shing.',
         ['🎥 Film izlash','🍿 Bugungi film','🎦 Filmlar','❤️ Tanlash yoki olib tashlash','⭐ Sevimlilar','🌟 Baho berish','👁 Ko‘rildi yoki qaytarish','🎟 Ko‘rilmaganlar'],movies,
         FILMS=['The General · komediya · 1926','Sherlock Jr. · detektiv · 1924','A Trip to the Moon · fantastika · 1902','The Gold Rush · komediya · 1925','Metropolis · fantastika · 1927','Safety Last! · komediya · 1923'])

def cart(text,s,mode):
    cart=s.get('cart',{})
    if any(k not in [str(n+1) for n in range(len(PRODUCTS))] for k in cart):
        s['cart']={}
        s['receipt']=''
        return 'Mahsulotlar o‘zgardi. Savatni qaytadan to‘ldiring.'
    if text==BUTTONS[6]:
        s['mode']='quantity'
        return 'Raqam va yangi miqdorni yozing. Misol, 2 1'
    if mode=='quantity':
        parts=text.split()
        if len(parts)!=2 or parts[0] not in cart or not parts[1].isdecimal() or len(parts[1])>2 or not int(parts[1]):
            return 'Savatdagi raqam va 1–99 oralig‘idagi miqdor kerak.'
        cart[parts[0]]=int(parts[1])
        s['receipt']=''
        s['mode']=''
        text=BUTTONS[1]
    if text==BUTTONS[7]:
        s['mode']='search'
        return 'Qidirish uchun nomning bir qismini yozing.'
    if mode=='search':
        found=[str(i+1)+'. '+p[0]+' · '+str(p[1])+' so‘m' for i,p in enumerate(PRODUCTS) if text.lower() in p[0].lower()]
        if not found:return 'Topilmadi. Boshqa nom yozing.'
        s['mode']='add'
        return '\n'.join(found)+'\nRaqam va miqdorni yozing.'
    if text==BUTTONS[8]:
        if TITLE=='Restoran':
            if not cart:return 'Avval taom tanlang.'
            s['mode']='split'
            return 'Hisobni nechta kishiga bo‘lamiz?'
        s['mode']='cap'
        return 'Bir mahsulot uchun eng katta narxni yozing.'
    if mode in ('split','cap'):
        if not text.isdecimal() or len(text)>10 or not int(text):return 'Musbat son yozing.'
        n=int(text)
        if mode=='split':
            if n>100:return '100 kishigacha hisoblash mumkin.'
            s['mode']=''
            amount=sum([PRODUCTS[int(k)-1][1]*q for k,q in cart.items()])
            return 'Har kishiga '+str(amount//n)+' so‘m. Qoldiq · '+str(amount%n)+' so‘m.'
        s['mode']=''
        return '\n'.join([str(i+1)+'. '+p[0]+' · '+str(p[1]) for i,p in enumerate(PRODUCTS) if p[1]<=n]) or 'Bu narxda topilmadi.'
    if text==BUTTONS[0] or text=='/katalog':
        s['mode']='add'
        return '\n'.join([str(i+1)+'. '+p[0]+' · '+str(p[1])+' so‘m' for i,p in enumerate(PRODUCTS)])+'\nRaqam va miqdorni kiriting. Masalan, 2 3'
    if text==BUTTONS[2]:
        s['mode']='remove'
        return 'Olib tashlanadigan mahsulot raqamini kiriting.'
    if text==BUTTONS[3]:
        s['cart']={}
        s['receipt']=''
        return 'Savat tozalandi.'
    if text==BUTTONS[5]:return s.get('last','Hali buyurtma yuborilmagan.')
    if mode=='remove':
        if text not in cart:return 'Savatda bunday raqam yo‘q.'
        cart.pop(text)
        s['receipt']=''
        s['mode']=''
    elif text==BUTTONS[4]:
        if not cart:return 'Avval mahsulot tanlang.'
        s['mode']='details'
        return DETAILS
    elif mode=='details':
        if len(text)<4:return 'Batafsilroq yozing.'
        s['details']=text
        s['mode']=''
    elif text not in BUTTONS:
        args=text.split()
        if len(args) not in (1,2) or not all(x.isdecimal() and len(x)<=2 for x in args):return 'Mahsulot raqami va sonini yozing. Masalan, 1 2'
        n=int(args[0])
        count=int(args[1]) if len(args)==2 else 1
        if not 1<=n<=len(PRODUCTS) or not 1<=count<=99:return 'Raqam yoki miqdor xato.'
        total=cart.get(str(n),0)+count
        if total>99:return 'Har biridan 99 tagacha.'
        cart[str(n)]=total
        s['cart']=cart
        s['mode']=''
        s['receipt']=''
    if not cart:return 'Savat bo‘sh.'
    lines=[]
    total=0
    for k,q in cart.items():
        name,price=PRODUCTS[int(k)-1]
        total+=price*q
        lines.append(k+'. '+name+' × '+str(q)+' = '+str(price*q))
    summary=TITLE+'\n'+'\n'.join(lines)+'\nJami '+str(total)+' so‘m'
    if mode=='details':
        s['receipt']=summary+'\n'+text
        return s['receipt']+'\n/tasdiq — buyurtma va Telegram ID ni egasiga yuborish. /bekor — bekor qilish.'
    return summary+'\nRasmiylashtirish uchun '+BUTTONS[4]+' ni bosing.'

register('Do‘kon','Savdo','Mahsulot tanlang, savatni tahrirlang va yetkazishni so‘rang.',
         ['🛍 Mahsulotlar','🛒 Savatim','➖ Olib tashlash','🧹 Savatni bo‘shatish','📦 Buyurtma berish','🧾 Oxirgi buyurtma','✏️ Sonini o‘zgartirish','🔍 Nom bo‘yicha','💵 Narx chegarasi'],cart,
         PRODUCTS=[['Daftar',8000],['Ruchka',3000],['Albom',16000],['Qalam to‘plami',20000],['Ryukzak',150000]],DETAILS='Ism, aloqa va yetkazish manzilini bitta xabarda yozing.')
register('Restoran','Taom','Taomlar sonini belgilang, olib ketish yoki yetkazish uchun buyurtma bering.',
         ['🍽 Taomlar','🥡 Buyurtmam','➖ Taomni chiqarish','🧹 Tozalash','🚚 Rasmiylashtirish','🧾 Oxirgi buyurtma','✏️ Sonini o‘zgartirish','🔍 Taom topish','🧮 Hisobni bo‘lish'],cart,
         PRODUCTS=[['Osh',35000],['Manti',28000],['Somsa',9000],['Non',4000],['Choy',6000],['Salat',12000]],DETAILS='Olib ketish vaqti yoki yetkazish manzilini, ism va aloqani yozing.')

def booking(text,s,mode):
    if text==BUTTONS[0]:
        s['mode']='service'
        s['receipt']=''
        return '\n'.join([str(i+1)+'. '+v for i,v in enumerate(SERVICES)])+'\nXizmat raqamini tanlang.'
    if text==BUTTONS[1]:return s.get('receipt') or 'Hozircha so‘rov yo‘q. Xizmatni tanlang.'
    if text in BUTTONS[4:6]:
        if not s.get('service'):return 'Avval xizmat tanlang.'
        s['receipt']=''
        if text==BUTTONS[4] or not s.get('date'):
            s['mode']='date'
            return 'Yangi kun va oyni kiriting. Masalan, 02.12'
        s['mode']='time'
        return 'Yangi vaqtni yuboring. Masalan, 13:30'
    if text==BUTTONS[2]:return s.get('last','Hali so‘rov yuborilmadi.')
    if text==BUTTONS[3]:
        s['receipt']=''
        return 'Qoralama bekor qilindi. Yuborilgan so‘rov bo‘yicha /xabar orqali bog‘laning.'
    if mode=='service':
        if not text.isdecimal() or len(text)>2 or not 1<=int(text)<=len(SERVICES):return 'Ro‘yxatdagi raqamni yozing.'
        s['service']=SERVICES[int(text)-1]
        s['mode']='date'
        return 'Kun va oyni kiriting. Masalan, 25.04'
    if mode=='date':
        if len(text)!=5 or text[2]!='.' or not (text[:2]+text[3:]).isdecimal():return 'Kun.oy formatidan foydalaning.'
        d=int(text[:2])
        m=int(text[3:])
        if not 1<=m<=12 or not 1<=d<=[31,29,31,30,31,30,31,31,30,31,30,31][m-1]:return 'Sanani tuzating.'
        s['date']=text
        s['mode']='time'
        return '09:00–18:00 orasida yarim soatlik vaqt tanlang. Masalan, 14:30'
    if mode=='time':
        if len(text)!=5 or not text[:2].isdecimal() or not 9<=int(text[:2])<=18 or text[2:] not in (':00',':30') or text=='18:30':return 'Ish vaqti 09:00–18:00.'
        s['time']=text
        s['mode']='name'
        return 'Ismingiz va aloqa usulini yozing.'
    if mode=='name':
        if len(text)<4:return 'Ism va aloqa kerak.'
        s['receipt']=s['service']+' · '+s['date']+' '+s['time']+'\n'+text
        s['mode']=''
        return s['receipt']+'\n/tasdiq — so‘rov va Telegram ID ni egasiga yuborish. Vaqtni u tasdiqlaydi. /bekor'
    return 'Xizmatni tanlang.'

register('Navbat','Xizmat','Sartaroshga yozilish uchun sana va vaqt so‘rovini yuboring.',
         ['💈 Xizmatlar','📆 Qoralama','📨 So‘nggi so‘rov','✖ Qoralamani bekor qilish','🗓 Sanani almashtirish','🕒 Vaqtni almashtirish'],booking,
         SERVICES=['Soch olish · 30 daqiqa','Soqol tekislash · 20 daqiqa','Soch va soqol · 50 daqiqa'])

def quiz(text,s,mode):
    if text==BUTTONS[4]:
        return 'Oxirgi natijalar · '+(', '.join([str(x)+'/'+str(len(TEST)) for x in s.get('results',[])]) or 'hali yo‘q')
    if text==BUTTONS[5]:
        return 'Javoblar · '+str(max(0,s.get('pos',0)))+' / '+str(len(TEST))+' · To‘g‘ri · '+str(s.get('score',0))
    if text==BUTTONS[0]:
        s['pos']=0
        s['score']=0
        s['errors']=[]
    if text==BUTTONS[1]:return 'Eng yaxshi natija · '+str(s.get('best',0))+'/'+str(len(TEST))
    if text==BUTTONS[2]:return '\n'.join(s.get('errors',[])) or 'Xato qayd etilmagan.'
    pos=s.get('pos',-1)
    if not 0<=pos<len(TEST):return 'Testni boshlang.'
    prefix=''
    if text not in BUTTONS:
        if text.upper() not in ['A','B','C']:return 'A, B yoki C deb javob bering.'
        q,answers,right=TEST[pos]
        if text.upper()==right:
            s['score']+=1
            prefix='To‘g‘ri!\n'
        else:
            prefix='To‘g‘ri javob · '+answers['ABC'.index(right)]+'\n'
            s['errors'].append(q+' → '+answers['ABC'.index(right)])
        pos+=1
        s['pos']=pos
    if pos==len(TEST):
        s['best']=max(s.get('best',0),s['score'])
        s['results']=(s.get('results',[])+[s['score']])[-10:]
        return prefix+'Natija · '+str(s['score'])+'/'+str(len(TEST))
    q,answers,right=TEST[pos]
    return prefix+str(pos+1)+'. '+q+'\n'+'\n'.join(['ABC'[i]+') '+answers[i] for i in range(3)])

register('Test','Ta’lim','A, B yoki C deb javob bering. Xatolar va rekord saqlanadi.',
         ['🏁 Testni boshlash','🏆 Rekord','📋 Xatolarim','▶ Davom etish','📈 Urinishlar','📊 Joriy hisob'],quiz,
         TEST=[['12 × 8',['96','86','108'],'A'],['144 ning kvadrat ildizi',['14','11','12'],'C'],['2 soat necha daqiqa?',['100','120','180'],'B'],['80 ning 25 foizi',['20','25','40'],'A'],['9² − 1',['79','80','81'],'B'],['Uchburchak ichki burchaklari yig‘indisi',['90°','360°','180°'],'C']])

def budget(text,s,mode):
    rows=s.get('rows',[])
    if text==BUTTONS[6]:
        s['mode']='limit'
        return 'Davr uchun xarajat chegarasini so‘mda yozing.'
    if mode=='limit':
        if not text.isdecimal() or len(text)>12 or not int(text):return 'Musbat summa yozing.'
        s['limit']=int(text)
        s['mode']=''
    if text==BUTTONS[7]:
        costs=[-r[0] for r in rows if r[0]<0]
        if not costs:return 'Chiqim yo‘q.'
        return 'O‘rtacha xarajat · '+str(sum(costs)//len(costs))+' so‘m. Eng katta · '+str(max(costs))
    if text in BUTTONS[:2]:
        s['mode']='in' if text==BUTTONS[0] else 'out'
        return 'So‘m va toifani yozing. Masalan, 25000 transport'
    if text==BUTTONS[3]:
        return '\n'.join([str(r[0])+' · '+r[1] for r in rows[-12:]]) or 'Yozuv yo‘q.'
    if text==BUTTONS[4]:
        if not rows:return 'Yozuv yo‘q.'
        rows.pop()
    if text==BUTTONS[5]:
        groups={}
        for price,key in rows:
            if price<0:groups[key]=groups.get(key,0)-price
        return '\n'.join([k+' · '+str(v) for k,v in groups.items()]) or 'Chiqim yo‘q.'
    if mode in ('in','out'):
        parts=text.split()
        if len(parts)<2 or not parts[0].isdecimal() or len(parts[0])>12 or int(parts[0])==0:return 'Musbat butun summa va toifani yozing.'
        if len(rows)>=50:return '50 yozuv saqlandi. Hisobotni nusxalab, yangi davr uchun /reset ni bosing.'
        rows.append([int(parts[0])*(1 if mode=='in' else -1),' '.join(parts[1:]).lower()[:16]])
        s['rows']=rows
        s['mode']=''
    inc=sum([r[0] for r in rows if r[0]>0])
    out=-sum([r[0] for r in rows if r[0]<0])
    return 'Kirim · '+str(inc)+'\nChiqim · '+str(out)+'\nQoldiq · '+str(inc-out)+' so‘m'+('\nLimitdan qolgan · '+str(s['limit']-out) if 'limit' in s else '')

register('Budjet','Hisob','Kirim va chiqimlarni toifalar bo‘yicha kuzating.',
         ['🟢 Kirim','🔴 Chiqim','💰 Balans','🧾 Tarix','↩ Oxirgisini qaytarish','📊 Toifalar','🎯 Chiqim chegarasi','📊 O‘rtacha chiqim'],budget)

def tasks(text,s,mode):
    rows=s.get('tasks',[])
    if text==BUTTONS[5]:
        return '\n'.join([str(i+1)+'. '+r[0] for i,r in enumerate(rows) if not r[1]]) or 'Bajarilmagan vazifa yo‘q.'
    if text==BUTTONS[6]:
        s['mode']='rename'
        return 'Vazifa raqami va yangi nomini yozing. Masalan, 1 Kitob o‘qish'
    if mode=='rename':
        parts=text.split()
        if len(parts)<2 or not parts[0].isdecimal() or len(parts[0])>2 or not 1<=int(parts[0])<=len(rows) or len(text)>48:return 'Ro‘yxatdagi raqam va qisqa nomni kiriting.'
        rows[int(parts[0])-1][0]=' '.join(parts[1:])
        s['mode']=''
    if text==BUTTONS[0]:
        s['mode']='add'
        return 'Vazifani yozing. Muhim bo‘lsa boshiga ! qo‘ying.'
    if text in BUTTONS[2:4]:
        s['mode']='toggle' if text==BUTTONS[2] else 'remove'
        return 'Vazifa raqamini yozing.'
    if mode=='add':
        if len(rows)>=20 or len(text)>48:return 'Ko‘pi bilan 20 vazifa va 48 belgi.'
        rows.append([text,False])
        s['tasks']=rows
        s['mode']=''
    if mode in ('toggle','remove'):
        if not text.isdecimal() or len(text)>2 or not 1<=int(text)<=len(rows):return 'Ro‘yxatdagi raqamni yozing.'
        i=int(text)-1
        if mode=='toggle':rows[i][1]=not rows[i][1]
        else:rows.pop(i)
        s['mode']=''
    done=len([r for r in rows if r[1]])
    lines=[str(i+1)+'. '+('✅ ' if r[1] else '▫️ ')+r[0] for i,r in enumerate(rows) if text!=BUTTONS[4] or r[0].startswith('!')]
    return 'Bajarildi · '+str(done)+'/'+str(len(rows))+'\n'+('\n'.join(lines) or 'Ro‘yxat bo‘sh.')

register('Vazifalar','Reja','Reja tuzing, muhim ishlarni ajrating va natijani belgilang.',
         ['➕ Vazifa','🗓 Barcha ishlar','✅ Holatini o‘zgartirish','➖ O‘chirish','❗ Muhimlari','📝 Qolgan ishlar','✏️ Nomni o‘zgartirish'],tasks)

def dictionary(text,s,mode):
    words=s.get('words',WORDS)
    if text==BUTTONS[0]:
        s['mode']='add'
        return 'So‘z va tarjimani = bilan ajrating. Masalan, river = daryo'
    if text==BUTTONS[1]:return '\n'.join([k+' — '+v for k,v in words.items()])
    if text==BUTTONS[3]:return 'To‘g‘ri · '+str(s.get('ok',0))+' / '+str(s.get('total',0))
    if text==BUTTONS[4]:
        s['mode']='delete'
        return 'O‘chirish uchun inglizcha so‘zni kiriting.'
    if mode=='delete':
        key=text.lower()
        if key not in words:return 'So‘z topilmadi.'
        words.pop(key)
        s['words']=words
        s['mode']=''
        return 'So‘z o‘chirildi.'
    if mode=='add':
        parts=text.lower().split('=')
        if len(parts)!=2 or not all(0<len(x.strip())<=24 for x in parts):return 'Ikki so‘zni = bilan ajrating. Har biri 24 belgigacha.'
        if len(words)>=23:return 'Avval bitta so‘zni o‘chiring.'
        words[parts[0].strip()]=parts[1].strip()
        s['words']=words
        s['mode']=''
        return 'Saqlandi.'
    if not words:return 'Avval so‘z qo‘shing.'
    if text==BUTTONS[5]:
        s['mode']='reverse'
        return 'O‘zbekcha so‘zni yozing.'
    if mode=='reverse':
        keys=[k for k,v in words.items() if v.lower()==text.lower()]
        s['mode']=''
        return ', '.join(keys) or 'Tarjima topilmadi.'
    if text==BUTTONS[6]:
        return '\n'.join([key+' — '+words[key] for key in s.get('missed',[]) if key in words]) or 'Takrorlash uchun so‘z yo‘q.'
    if mode=='answer':
        right=words[s['key']]
        ok=text.lower()==right
        missed=s.get('missed',[])
        if s['key'] in missed:missed.remove(s['key'])
        if not ok:missed.append(s['key'])
        s['missed']=missed[-12:]
        s['total']=s.get('total',0)+1
        s['ok']=s.get('ok',0)+(1 if ok else 0)
        s['mode']=''
        return ('To‘g‘ri!' if ok else 'To‘g‘ri tarjima · '+right)+' Yana mashq qilish uchun Mashqni bosing.'
    if text==BUTTONS[2]:
        n=s.get('idx',0)%len(words)
        s['key']=list(words.keys())[n]
        s['idx']=n+1
        s['mode']='answer'
        return s['key']+' so‘zini tarjima qiling.'
    return words.get(text.lower(),'So‘z topilmadi.')

register('Lug‘at','Ta’lim','So‘zlar qo‘shing, tarjima qiling va yodlash mashqini bajaring.',
         ['📝 So‘z qo‘shish','📖 So‘zlar','🧠 Mashq','📈 Natijam','➖ So‘zni o‘chirish','🔄 Teskari tarjima','🧩 Xato so‘zlar'],dictionary,
         WORDS={'book':'kitob','road':'yo‘l','tree':'daraxt','light':'yorug‘lik','friend':'do‘st'})

def reader(text,s,mode):
    books=s.get('books',{})
    if text==BUTTONS[0]:
        s['mode']='book'
        return 'Kitob nomi va betlar sonini yuboring. Masalan, O‘tkan kunlar = 400'
    if text==BUTTONS[1]:
        return '\n'.join([k+' · '+str(v[0])+'/'+str(v[1]) for k,v in books.items()]) or 'Kitob qo‘shing.'
    if text==BUTTONS[4]:return 'Jami o‘qilgan bet · '+str(sum([v[0] for v in books.values()]))+'\nTugallangan kitob · '+str(len([v for v in books.values() if v[0]==v[1]]))
    if mode=='book':
        pair=text.split('=')
        if len(pair)!=2 or not pair[1].strip().isdecimal() or len(pair[1].strip())>5 or not 1<=len(pair[0].strip())<=45 or not int(pair[1]):return 'Kitob = betlar soni shaklida yozing.'
        title=pair[0].strip()
        if title in books:return 'Kitob allaqachon bor. Tanlash uchun nomini yuboring.'
        if len(books)>=18:return 'Javondan avval kitob olib tashlang.'
        books[title]=[0,int(pair[1])]
        s['books']=books
        s['book']=title
        s['mode']=''
    elif text==BUTTONS[2]:
        s['mode']='pick'
        return 'Javondagi kitob nomini yozing.'
    elif mode=='pick' or text in books:
        if text not in books:return 'Bu kitob javonda yo‘q.'
        s['book']=text
        s['mode']=''
    key=s.get('book','')
    if key not in books:return 'Avval kitob tanlang.'
    if text==BUTTONS[6]:
        s['mode']='goal'
        return 'Bir kunda necha bet o‘qimoqchisiz?'
    if mode=='goal':
        if not text.isdecimal() or len(text)>4 or not int(text):return '1 dan 9999 gacha yozing.'
        s['daily']=int(text)
        s['mode']=''
    if text==BUTTONS[7]:
        return '\n'.join([k for k,v in books.items() if v[0]==v[1]]) or 'Hali kitob tugatilmadi.'
    if text==BUTTONS[5]:
        books.pop(key)
        return 'Kitob javondan olindi.'
    if text==BUTTONS[3]:
        s['mode']='page'
        return 'Nechanchi betgacha o‘qidingiz?'
    if mode=='page':
        if not text.isdecimal() or len(text)>5 or int(text)>books[key][1]:return 'Mavjud betni kiriting.'
        books[key][0]=int(text)
        s['mode']=''
    page,total=books[key]
    return key+' · '+str(page*100//total)+'%\nQolgan bet · '+str(total-page)+('\nQolgan kun · '+str((total-page+s['daily']-1)//s['daily']) if s.get('daily') else '')

register('Kitobxon','Mutolaa','Kitob javonini yuriting va o‘qish foizini hisoblang.',
         ['📘 Kitob qo‘shish','📚 Javon','📖 Kitob tanlash','🔖 Betni saqlash','📊 Hisobot','➖ Javondan olish','🎯 Kunlik reja','🏆 Tugallanganlar'],reader)

# Preserve old keyboards when users upgrade the service.
legacy={}
for labels in [('📺 Mavsumlar', '🔖 Davom ettirish'), ('🧸 Yosh bo‘yicha', '🌛 Uyqu oldidan'), ('🎧 Kayfiyat', '💿 Pleylist'), ('🎙 Suhbatlar', '⏱ Vaqt belgisi'), ('📚 Mualliflar', '🎧 Boblar'), ('🎥 Premyera', '📅 Sanalar'), ('📖 O‘qish', '🔖 Xatcho‘p'), ('🌄 Albomlar', '📸 Surat olish')]:
    legacy[labels]=[('🎭 Drama', 'Qahramonning eng qiyin qaroriga e’tibor bering. Drama uchun /find drama'), ('🚀 Fantastika', 'Kelajak haqidagi asarlarni /find fantastika bilan izlang.')]
for labels in [('🛍 Mahsulotlar', '🛒 Buyurtma'), ('👕 O‘lchamlar', '🎨 Rang tanlash'), ('👟 Razmer', '📦 Mavjudlik'), ('💻 Qurilmalar', '⚖ Taqqoslash'), ('💐 Guldastalar', '💌 Tabrik'), ('📕 Kitob izlash', '📚 Band qilish'), ('🛋 Xonalar', '📐 O‘lchov'), ('🎁 G‘oyalar', '🎀 Qadoqlash'), ('🚗 Model', '🔧 Detal so‘rash'), ('🧶 Ishlar', '✂ Maxsus buyurtma')]:
    legacy[labels]=[('📦 Tanlash', 'Model, miqdor va rangni /save bilan qayd qiling.'), ('🚚 Yetkazish', 'Hudud va mahsulot nomini /xabar bilan yuboring, yetkazish narxini so‘rang.')]
for labels in [('🇬🇧 Kun iborasi', '✍ Mashq'), ('➗ Kasrlar', '🧩 Misol'), ('🗺 Davrlar', '📝 Takrorlash'), ('❓ Savol', '✅ Javob'), ('🐍 Birinchi kod', '🧪 Mashq'), ('💬 Salomlashish', '📖 So‘zlar'), ('🗾 Salom', '🔢 Sonlar'), ('🌍 Poytaxtlar', '🧭 Amaliyot'), ('♟ Debyut', '♞ Taktika'), ('🎓 Kurslar', '📋 Ro‘yxat')]:
    legacy[labels]=[('⏱ 5 daqiqa', 'Bir mavzuni tanlang. 3 daqiqa o‘qing va 2 daqiqa yoddan tushuntiring.'), ('📝 Takrorlash', 'O‘rgangan uchta tushunchani yozing. /save bilan eng qiyinini saqlang.')]
for labels in [('🍽 Menyu', '🪑 Stol band qilish'), ('🍚 Osh turlari', '🥗 Porsiya'), ('🍕 Pitsalar', '🧀 Qo‘shimchalar'), ('☕ Qahva', '🧊 Muzli ichimlik'), ('🎂 Tortlar', '🧁 Bezak'), ('🥣 Nonushta', '🍅 Salat'), ('🍔 Kombolar', '🍟 Tanlov'), ('🥖 Nonlar', '🥨 Oldindan buyurtma'), ('🍎 Mavsum', '🍇 Savat'), ('🍨 Ta’mlar', '🍦 Aralashma')]:
    legacy[labels]=[('🥗 Tarkibi', 'Taom nomini /xabar orqali yuborib, ingredientlarini so‘rang.'), ('🛍 Olib ketish', 'Taom, porsiya soni va vaqtni /xabar bilan yuboring. Tasdiqni kuting.')]
for labels in [('🧰 Usta topish', '🔨 Buyurtma'), ('💈 Uslublar', '✂ Navbat'), ('🛠 Xizmatlar', '🚙 Qabul'), ('🧹 Paketlar', '🪟 Hisob so‘rash'), ('📷 Portfolio', '🗓 Suratga olish'), ('🪡 Tikish', '🧵 Ta’mirlash'), ('🖨 Chop etish', '📄 Narx so‘rash'), ('🚲 Yetkazish', '📍 Yo‘nalish'), ('🖥 Diagnostika', '🧑\u200d💻 Yordam'), ('💡 Savollar', '💬 Operator')]:
    legacy[labels]=[('📅 Vaqt tanlash', '/xabar bilan sana, qulay vaqt va kerakli xizmatni yozing.'), ('🧾 Smeta', 'Ish hajmi va materiallarni sanab, /xabar bilan narx so‘rang.')]
for labels in [('🏨 Xonalar', '🛎 Bron'), ('🕌 Yo‘nalish', '📸 Kadr'), ('🌆 Shaharda', '📍 Gid'), ('🚇 Metro', '🌳 Sayr'), ('🗣 Tillar', '👣 Ekskursiya'), ('🚘 Avtopark', '🔑 Ijara'), ('🎒 Ro‘yxat', '🧳 Qayd'), ('🏛 Zallar', '🖼 Eksponat'), ('🚴 Marshrut', '🎒 Tayyorlanish'), ('🏡 Uylar', '🌲 Sana')]:
    legacy[labels]=[('📍 Reja', '/save bilan manzil, borish va qaytish vaqtini yozib qo‘ying.'), ('🎒 Tayyorgarlik', 'Hujjat, chipta va zaryadlovchini tekshiring. Manzilni oflayn saqlang.')]
for labels in [('🎨 Portfolio', '🖌 Brif'), ('🎞 Ishlar', '✂ Montaj'), ('✏ Mavzular', '💬 Taklif'), ('🪶 Satrlar', '📜 Mashq'), ('✏ Eskiz', '🌗 Soya'), ('🎸 Akkordlar', '🎼 Ritm'), ('📓 Syujet', '🖋 Qahramon'), ('🪴 Ranglar', '🛋 Reja'), ('📆 Hafta', '📹 Video'), ('🔷 Uslub', '📝 Topshiriq')]:
    legacy[labels]=[('✨ Mashq', 'Bir fikrni uch xil uslubda ifodalang. Eng qisqa variantini tanlang.'), ('🎯 Loyiha', 'Natija, auditoriya va muddatni /save bilan yozib qo‘ying.')]
for labels in [('❔ Savol', '🏆 Tekshirish'), ('🧠 Topishmoq', '🔍 Yechim'), ('🔤 Qoida', '🎲 Boshlash'), ('🎮 Turnirlar', '🥇 Jamoa'), ('🕹 Loyihalar', '🐞 Xato'), ('🧩 Masala', '💡 Izoh'), ('🎲 Qoida', '🏁 Marra'), ('🗝 Vazifa', '🚪 Keyingi bosqich'), ('🧠 Eslang', '🔎 Tekshiruv'), ('🤖 Robot', '📍 Natija')]:
    legacy[labels]=[('🏁 Yangi raund', '60 soniyada avvalgi natijani yaxshilab ko‘ring.'), ('🏆 Natija', '/save bilan ochkolarni saqlang. /list orqali oldingi natijalarni solishtiring.')]
for labels in [('📔 Bugun', '🌙 Yakun'), ('✅ Vazifa', '☑ Bajarildi'), ('🗓 Dushanba', '📋 Yakshanba'), ('🛒 Qo‘shish', '🧾 Xaridlar'), ('📖 Kartochka', '🔄 Takrorlash'), ('📚 O‘qish', '📝 Xulosa'), ('💭 Yangi g‘oya', '🎯 Saralash'), ('📒 Tayyorgarlik', '⏳ Takrorlash'), ('🎉 Dastur', '📩 Qatnashish'), ('📌 Kun tartibi', '📝 Bayonnoma')]:
    legacy[labels]=[('📌 Ustuvorlik', 'Bugun tugatadigan bitta ishni tanlang. /save bilan yozing.'), ('✅ Yakun', '/list ni oching. Bajarilgan bandlarni /forget matn bilan olib tashlang.')]
for labels in [('💼 Vakansiyalar', '📨 Murojaat'), ('🏘 E’lonlar', '📣 Taklif'), ('⚽ Mashg‘ulotlar', '🏅 A’zolik'), ('🥅 Uchrashuvlar', '📋 Tarkib'), ('🤝 Loyihalar', '🌱 Qo‘shilish'), ('📚 Fond', '📖 So‘rov'), ('🎟 Uchrashuvlar', '💬 Mavzu'), ('📰 Ruknlar', '📬 Tahririyat'), ('❓ Savol berish', '📌 Javoblar'), ('⭐ Baho', '🛠 Yaxshilash')]:
    legacy[labels]=[('📣 E’lon berish', 'Sarlavha, vaqt va tavsifni /xabar orqali admin ko‘rigiga yuboring.'), ('🤝 Hamkorlik', 'Taklifingiz va qanday yordam berishingizni /xabar orqali ayting.')]
legacy[('🌙 Janrlar', '🎬 Qismlar')]=[('⚔️ Sarguzasht', '/find sarguzasht orqali qidiring.'), ('🌸 Romantika', '/find romantika orqali qidiring.'), ('🏐 Sport', '/find sport orqali qidiring.'), ('🪄 Fantastika', '/find fantastika orqali qidiring.')]
legacy[('🎞 Film topish', '🍿 Kechki tanlov')]=[('😂 Komediya', 'Tavsiya — The General (1926). Baster Kitonning poyezddagi sarguzashtlari.'), ('🚀 Fantastika', 'Tavsiya — A Trip to the Moon (1902). Oyga sayohat haqidagi qisqa film.'), ('🗺 Sarguzasht', 'Tavsiya — The Gold Rush (1925). Alyaskada oltin izlash hikoyasi.'), ('🕵️ Detektiv', 'Tavsiya — Sherlock Jr. (1924). Kinomexanik tushida detektivga aylanadi.')]
