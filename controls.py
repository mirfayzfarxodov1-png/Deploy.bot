"""Shared access rules for webhooks and exported polling bots."""
import re

def settings(admins, channels):
    if not isinstance(admins,list) or not isinstance(channels,list) or len(admins)>8 or len(channels)>4:
        raise ValueError("8 ta admin va 4 ta kanalga ruxsat bor.")
    ids=[]
    for uid in admins:
        if not re.fullmatch('[1-9][0-9]{0,15}',str(uid)) or int(uid)>=2**53:
            raise ValueError("Adminning raqamli Telegram ID sini yozing.")
        ids.append(int(uid))
    result=[]
    for channel in channels:
        if not isinstance(channel,str): raise ValueError("Kanal formati xato.")
        name=channel.strip().lower()
        if not re.fullmatch(r'@[a-z][a-z0-9_]{3,31}',name):
            raise ValueError("Ochiq kanal nomini @kanal shaklida kiriting.")
        result.append(name)
    return dict(admins=sorted(set(ids)),channels=list(dict.fromkeys(result)))

def member(result):
    return result.get('status') in ('creator','administrator','member') or (
        result.get('status')=='restricted' and result.get('is_member') is True)

def join_message(channels):
    return "Davom etish uchun kanallarga obuna bo‘ling.\n"+"\n".join("https://t.me/"+ch[1:] for ch in channels)+"\n\nObuna bo‘lgach /tekshir ni bosing."

def change(text,current):
    cmd,_,arg=text.partition(' ')
    admins,channels=current['admins'][:],current['channels'][:]
    arg=arg.strip()
    if cmd=='/admin_add': admins.append(arg)
    elif cmd=='/admin_del': admins=[uid for uid in admins if str(uid)!=arg]
    elif cmd=='/kanal': channels.append(arg)
    elif cmd=='/kanal_del': channels=[v for v in channels if v!=arg.lower()]
    else: return None
    return settings(admins,channels)

def panel(cfg,total,owner):
    lines=['⚙️ Admin panel',f"Katalog · {total} ta yozuv",
           '/add Nomi | Tavsif — qo‘shish','/del Nomi — o‘chirish','/katalog — ro‘yxat']
    if owner:
        lines.extend(['','Adminlar · '+(', '.join(map(str,cfg['admins'])) or 'yo‘q'),
                      '/admin_add ID   /admin_del ID','','Majburiy obuna · '+(', '.join(cfg['channels']) or 'o‘chiq'),
                      '/kanal @kanal   /kanal_del @kanal','Botni avval kanalga administrator qilib qo‘shing.'])
    return '\n'.join(lines)

# Telegram keyboard, also available in portable downloads.
ACTIONS={'🔎 Qidirish':'/find','📚 Katalog':'/katalog','🎲 Tasodifiy':'/random',
         '⭐ Saqlash':'/save','🗂 Saqlanganlar':'/list','✉️ Murojaat':'/xabar',
         '🗑 Qayddan o‘chirish':'/forget','❔ Yordam':'/yordam','🏠 Bosh menyu':'/start'}
PROMPTS={'/find':'Qidiriladigan nom yoki so‘zni yozing.','/save':'Saqlash uchun matn yuboring.',
         '/forget':'O‘chirish uchun saqlangan matnni yozing.',
         '/xabar':'Keyingi matningiz Telegram ID bilan egasiga yuboriladi. Bekor qilish uchun /cancel.'}
def action(t,labels,mode):
    if t in ACTIONS: t=ACTIONS[t]
    if t in ('/cancel','/menu'): t='/start'
    if t in labels and 'Film topish' in t:t='/find'
    if t in labels and 'Kechki tanlov' in t:t='/random'
    if t in PROMPTS:return t,PROMPTS[t]+'\n/cancel — qaytish',t
    if mode in PROMPTS and t and t not in labels and not t.startswith('/'):t=mode+' '+t
    return t,None,None

def empty_hint(labels):
    if any('Film topish' in l for l in labels):
        return 'Hali film yuklanmagan. Kino tavsiyalari uchun janr tanlang yoki /xabar orqali film so‘rang.\nAdmin video izohiga /add Film nomi deb yozadi.'
    return 'Katalogga hali yozuv qo‘shilmagan. Bot egasiga /xabar yuboring. Admin uchun /add Nomi | Tavsif.'

def confirm_request(state,text):
    """Only a direct /tasdiq message can send a previously displayed request."""
    receipt=state.get('receipt')
    if not isinstance(receipt,str) or not receipt.strip():return 'Tasdiqlanadigan so‘rov yo‘q.',None
    state['mode']=''
    state['receipt']=''
    if text=='/bekor':return 'So‘rov bekor qilindi.',None
    state['last']=receipt[:1400]
    state['cart']={}
    return 'So‘rov egasiga yetkazildi. Uning javobini kuting.',state['last']


def keyboard(labels):
    if not labels:return {'remove_keyboard':True}
    buttons=[]
    for i,label in enumerate(labels):
        button={'text':label}
        if label in ('/cancel','/bekor') or label.startswith(('🗑','✖')):button['style']='danger'
        elif label.startswith(('✅','🚀','/fayllar','/tasdiq','📦')):button['style']='success'
        elif i==0 or label in ('/tarix','💬 Suhbatlar'):button['style']='primary'
        buttons.append(button)
    return {'keyboard':[buttons[i:i+2] for i in range(0,len(buttons),2)],'resize_keyboard':True}
