import os,ast,asyncio,time,secrets,re,logging
from pathlib import Path
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from templates import ideas, source, search, legacy
from generator import bundle,project_files,pack
import runtime,controls,intelligence,storage,recovery,sdk_export
from functools import lru_cache
from collections import OrderedDict
from contextlib import asynccontextmanager
import httpx,uvicorn
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import HTMLResponse,JSONResponse
from cryptography.fernet import Fernet

logging.getLogger('httpx').setLevel(logging.WARNING)
import hashlib,base64,hmac,json
from storage import init,q,transaction,dsn
master=os.getenv("BOT_TOKEN","").strip()
site=(os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL","")).rstrip("/")
secret=os.getenv("DATA_KEY","")
if master and (len(secret)<32 or not site.startswith("https://")):
    raise RuntimeError("Set DATA_KEY (32+ characters) and HTTPS address")
vault=Fernet(base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())) if secret else None
init()
def fail(s):
    raise ValueError(s)
@lru_cache(maxsize=96)
def check(src):
    bad="Faqat namunadagi if text == ... va return qatorlaridan foydalaning."
    if not isinstance(src,str) or len(src.encode())>65536 or len(src.splitlines())>410:
        fail("Kod 64 KB va 410 qatordan oshmasin.")
    if any(len(line.encode())>9000 for line in src.splitlines()) or re.search(r"\d{5,16}:[a-zA-Z0-9_-]{25,}",src):
        fail("Kodda token yoki juda uzun qator bor. Tokenni koddan olib tashlang.")
    try:
        tree=ast.parse(src)
        if not (len(tree.body)==1): fail(bad)
        f=tree.body[0]
        if not (isinstance(f,ast.FunctionDef) and f.name=='reply' and not f.decorator_list and not f.returns and not getattr(f,'type_params',None)): fail(bad)
        if not (ast.dump(f.args)==ast.dump(ast.parse('def reply(text): pass').body[0].args)): fail(bad)
        def string(x):
            if not (isinstance(x,ast.Constant) and type(x.value)==str and 0<len(x.value.strip()) and len(x.value)<=1800): fail(bad)
            if "\x00" in x.value: fail(bad)
            if re.search(r"\d{5,16}:[a-zA-Z0-9_-]{25,}",x.value): fail(bad)
            x.value.encode()
            return x.value
        rules={}
        for block in f.body[:-1]:
            if not (isinstance(block,ast.If) and not block.orelse and len(block.body)==1): fail(bad)
            c=block.test
            if not (isinstance(c,ast.Compare) and isinstance(c.left,ast.Name) and c.left.id=='text'): fail(bad)
            if not (len(c.ops)==1 and isinstance(c.ops[0],ast.Eq) and isinstance(block.body[0],ast.Return)): fail(bad)
            k=string(c.comparators[0])
            if k in rules or len(k)>100 or '\n' in k or k!=k.strip(): fail(bad)
            rules[k]=string(block.body[0].value)
        if not (isinstance(f.body[-1],ast.Return) and '/start' in rules): fail(bad)
        rules[None]=string(f.body[-1].value)
        return rules
    except (SyntaxError,ValueError,AssertionError,AttributeError,RecursionError,IndexError):
        fail(bad)
def template(kind):
    hint={'Anime':'Anime nomini yozing. Qismlar ro‘yxati uchun /katalog ni bosing.','Kino':'Film nomini yozing yoki /katalog dan tanlang.','Do‘kon':'Mahsulot nomini yozing. Narxlarni ko‘rish uchun /katalog ni bosing.'}.get(kind,'Savolingizni yozing yoki /katalog ni bosing.')
    return f'''def reply(text):
    if text == "/start":
        return "{kind} botiga xush kelibsiz! /katalog ni bosing."
    if text == "/yordam":
        return "/katalog — ro‘yxat, /save matn — saqlash, /list — saqlanganlar"
    return "{hint}"
'''
def is_program(src):
    if not isinstance(src,str) or len(src)>65536: fail("64 KB gacha Python matni kerak.")
    if runtime.TOKEN.search(src): fail('Maxfiy kalitni fayldan olib tashlang.')
    try: check(src)
    except ValueError: return True
    return False

def validate(src):
    if is_program(src):
        runtime.execute(src,"/start",{})

def publish(owner,b,src,identity=None):
    validate(src)
    with transaction():
        row=q('SELECT owner FROM bots WHERE id=?',(b,)).fetchone()
        if identity:
            if row: fail("Bot allaqachon ulangan. Yangilashni tanlang.")
            if q('SELECT count(*) FROM bots WHERE owner=?',(owner,)).fetchone()[0]>=5: fail("Limit 5 ta bot.")
            name,token=identity
            q('INSERT INTO bots VALUES(?,?,?,?,1,0)',(b,owner,name,vault.encrypt(token.encode())))
        elif row!=(owner,): fail("Bot topilmadi.")
        v=q('SELECT coalesce(max(v),0)+1 FROM versions WHERE bot=?',(b,)).fetchone()[0]
        q('INSERT INTO versions VALUES(?,?,?)',(b,v,src))
        return v

def put(b,user,key,value):
    limit=2000 if user==0 else 200
    if q("SELECT count(*) FROM entries WHERE bot=? AND person=?",(b,user)).fetchone()[0]>=limit and not q("SELECT 1 FROM entries WHERE bot=? AND person=? AND key=?",(b,user,key)).fetchone():
        fail("Joy tugadi. Oldingi yozuvlarni olib tashlang.")
    q("INSERT INTO entries VALUES(?,?,?,?) ON CONFLICT(bot,person,key) DO UPDATE SET value=excluded.value",(b,user,key,value))

def remove(b,person,key):
    with transaction():
        if not person: q("DELETE FROM videos WHERE bot=? AND title=?",(b,key))
        return "Olib tashlandi." if q("DELETE FROM entries WHERE bot=? AND person=? AND key=?",(b,person,key)).rowcount else "Topilmadi."

def answer(b,user,t):
    owner,src=q('SELECT owner,src FROM bots JOIN versions ON id=bot WHERE id=? ORDER BY v DESC LIMIT 1',(b,)).fetchone()
    access=config(b)
    staff=user==owner or user in access['admins']
    if t=='/random':
        row=q('SELECT key,value FROM entries WHERE bot=? AND person=0 ORDER BY random() LIMIT 1',(b,)).fetchone()
        return f"{row[0]}\n{row[1]}" if row else "Hozircha bo‘sh."
    if t=='/xabar': return "/xabar matn yozing. Xabar va Telegram ID bot egasiga yuboriladi."
    if t.startswith('/add ') and staff:
        key,sep,val=t[5:].partition('|')
        if not sep or not key.strip() or not val.strip() or len(key)>60: return '/add Nomi | Tavsif yoki havola'
        with transaction():
            put(b,0,key.strip().casefold(),val.strip()[:1800])
            q("DELETE FROM videos WHERE bot=? AND title=?",(b,key.strip().casefold()))
        return "Katalogga qo‘shildi."
    if t.startswith('/save ') and t[6:].strip():
        put(b,user,t[6:][:80],t[6:][:500])
        return "Saqlandi."
    if t.startswith('/del ') and staff: return remove(b,0,t[5:].strip().casefold())
    if t.startswith('/forget '): return remove(b,user,t[8:].strip()[:80])
    if t.startswith('/find '):
        query=t[6:].strip().casefold()
        return '\n'.join(k for k, in q("SELECT key FROM entries WHERE bot=? AND person=0 ORDER BY key",(b,)) if query in k)[:1900] or "Topilmadi."
    if t in ('/list','/katalog'):
        return '\n'.join(x[0] for x in q('SELECT CASE WHEN person=0 THEN key ELSE value END FROM entries WHERE bot=? AND person=? ORDER BY key LIMIT 50',(b,user if t=='/list' else 0)))[:1900] or "Hozircha bo‘sh."
    match=q('SELECT value FROM entries WHERE bot=? AND person=0 AND key=?',(b,t.casefold())).fetchone()
    if is_program(src):
        if match: return match[0]
        row=q('SELECT value FROM conversations WHERE bot=? AND person=?',(b,user)).fetchone()
        prior=json.loads(row[0]) if row else {}
        msg,state=runtime.execute(src,t,prior)
        if state!=prior:
            q("INSERT INTO conversations VALUES(?,?,?) ON CONFLICT(bot,person) DO UPDATE SET value=excluded.value",(b,user,json.dumps(state)))
        return msg
    rules=check(src)
    return rules.get(t,match[0] if match else rules[None])
sessions={}; codes={}; pending={}; status={}; username=''
def listing(u):
    rows=q("""SELECT id,name,v,src,active,
        (SELECT count(*) FROM entries WHERE bot=id AND person=0),
        (SELECT count(*) FROM delivery WHERE bot=id AND received>=?)
        FROM bots JOIN versions ON bot=id WHERE owner=?
        AND v=(SELECT max(v) FROM versions WHERE bot=id) ORDER BY id""",(int(time.time())-86400,u))
    return [dict(id=b,name=n,v=v,src=s,active=bool(a),catalog=count,messages=messages,
                 state=status.get(b,'Ulangan') if a else 'To‘xtagan') for b,n,v,s,a,count,messages in rows]

def config(b):
    row=q("SELECT config FROM bot_controls WHERE bot=?",(b,)).fetchone()
    return json.loads(row[0]) if row else controls.settings([],[])

async def set_controls(b,u,admins,channels):
    row=q('SELECT token FROM bots WHERE id=? AND owner=?',(b,u)).fetchone()
    if not row: fail("Faqat bot egasi sozlay oladi.")
    cfg=controls.settings(admins,channels)
    if u in cfg['admins']: fail("Bot egasida barcha ruxsatlar bor.")
    tok=vault.decrypt(row[0]).decode()
    for ch in cfg['channels']:
        if ch in config(b)['channels']: continue
        try:
            details=await api(tok,'getChatMember',chat_id=ch,user_id=b)
        except Exception: fail(f"{ch} topilmadi. Botni kanalga admin qiling.")
        if details.get('status') not in ('administrator','creator'): fail(f"Botni {ch} ga admin qiling.")
    q('INSERT INTO bot_controls VALUES(?,?) ON CONFLICT(bot) DO UPDATE SET config=excluded.config',(b,json.dumps(cfg)))
    return cfg

async def missing_channels(cfg,tok,u):
    missing=[]
    for name in cfg['channels']:
        try: result=await api(tok,'getChatMember',chat_id=name,user_id=u)
        except Exception: fail("Obuna tekshirilmadi. Bot adminligini tekshiring, keyin /tekshir ni bosing.")
        if not controls.member(result): missing.append(name)
    return missing

def canonical(rules):
    js=lambda v: json.dumps(v,ensure_ascii=False)
    body=['def reply(text):']
    for k,v in rules.items():
        if k is not None:
            body.extend(['    if text == '+js(k)+':','        return '+js(v)])
    return '\n'.join(body+['    return '+js(rules[None]),''])

def preview_bundle(src):
    if is_program(src):
        validate(src)
        code,_,labels,adapted=runtime.prepare(src)
        return bundle({None:""},code if adapted else src,program=True,buttons=labels)
    rules=check(src)
    clean=canonical(rules)
    check(clean)
    return bundle(rules,clean)

def keys(src):
    labels=runtime.prepare(src)[2] if is_program(src) else [k for k in check(src) if k and k not in ('/start','/yordam','/katalog','/random','/list') and len(k)<=64][:20]
    return labels+[k for k,v in legacy.get(tuple(labels),[])]+list(controls.ACTIONS)

limits=OrderedDict()
def allow(key,cap,seconds):
    now=time.monotonic()
    n,expiry=limits.pop(key,(0,now+seconds))
    if expiry<=now: n,expiry=0,now+seconds
    limits[key]=(n+1,expiry)
    if len(limits)>5000: limits.popitem(last=False)
    return n<cap

def portable_zip(src,full=False):
    files=project_files(src,full,preview_bundle)
    if not full:files=sdk_export.include_sdk(files)
    return pack(files)

archive=portable_zip

async def send_code(u,src,full=False):
    if not allow(('zip',u),8,60): fail('Bir daqiqadan so‘ng urinib ko‘ring.')
    data=portable_zip(src,full)
    try:
        r=await client.post(f'https://api.telegram.org/bot{master}/sendDocument',
                data={'chat_id':str(u),'caption':'Python loyihasi • Ishga tushirish tartibi README ichida.'},
                files={'document':('BotMakon.zip',data,'application/zip')})
        return r.json().get('ok',False)
    except Exception:
        return False

async def api(tok,method,**kwargs):
    try:
        r=await client.post(f'https://api.telegram.org/bot{tok}/{method}',json=kwargs)
        data=r.json()
    except Exception:
        fail("Telegram bilan aloqa uzildi. Qayta urinib ko‘ring.")
    if not data.get('ok'): fail("Telegram so‘rovni rad etdi. Token va boshqa ishlayotgan nusxalarni tekshiring.")
    return data['result']
async def identify(tok):
    if not re.fullmatch(r'[0-9]{5,16}:[\w-]{25,100}',tok,re.ASCII): fail("Token formati xato.")
    me=await api(tok,'getMe')
    if str(me['id'])==master.split(':')[0]: fail("Bosh botni ulab bo‘lmaydi.")
    if (await api(tok,'getWebhookInfo'))['url'] not in ('',hook_url(me['id'])): fail("Avval mavjud webhookni o‘chiring.")
    return me['id'],('@'+me['username'],tok)
menu=['✨ Bot yaratish','🚀 Serverga chiqarish','🤖 Botlarim','🌐 Saytga kirish','🔍 Shablon izlash','📖 Yordam','🧠 AI bilan yaratish','💬 Suhbatlar']
def ideas_page(page):
    return "10 ta tayyor loyiha\n\n"+'\n'.join(f"/bot_{i['id']}  {i['name']} · {i['group']}" for i in ideas),[menu[4],'🏠 Bosh menyu']

def check_flows(src,trials):
    if not isinstance(trials,list) or not is_program(src):return 0
    passed=0
    for trial in trials[:3]:
        if not isinstance(trial,dict):continue
        steps=trial.get('inputs',[])
        expected=trial.get('contains','')
        if not isinstance(steps,list) or not 1<=len(steps)<=5 or not isinstance(expected,str):continue
        if any(not isinstance(step,str) or len(step)>200 or runtime.TOKEN.search(step) for step in steps):continue
        state={}
        for step in steps:
            reply,state=runtime.execute(src,step,state)
        if expected and expected.casefold() not in reply.casefold():
            fail('Sinov: '+str(steps)[:100]+' → kutilgan '+expected[:55]+', javob '+reply[:100])
        passed+=1
    return passed

def review_project(src,full):
    files=project_files(src,full,preview_bundle)
    if full:
        compile(src,'bot.py','exec')
        if 'BOT_TOKEN' not in src or 'OWNER_ID' not in src:
            fail('BOT_TOKEN va OWNER_ID muhit sozlamalari kerak.')
    elif is_program(src):
        _,state=runtime.execute(src,'/start',{})
        for label in runtime.prepare(src)[2][:12]:
            runtime.execute(src,label,state)
    return files

async def agent_turn(u,task,history,src,full):
    if not allow(('ai',u),6,300) or not allow('cloud',20,3600): fail("Bepul AI limiti tugadi. Biroz kuting.")
    result=await intelligence.chat(client,task,history,src,full)
    for attempt in range(2):
        code=result['code']
        if not code:
            if attempt: fail("AI kodni tuzata olmadi. Avvalgi versiya saqlandi.")
            return result
        try:
            if len(code)>18000: fail("Kod 18000 belgidan oshdi.")
            review_project(code,full)
            tested=0 if full else check_flows(code,result.get('trials',[]))
        except (ValueError,SyntaxError,OverflowError,RecursionError) as exc:
            if attempt or not allow('cloud',20,3600):
                fail("Kod tekshiruvdan o‘tmadi. "+str(exc)[:140])
            extra=history[-6:]+[dict(role='user',content=task),dict(role='assistant',content=result['answer'])]
            result=await intelligence.chat(client,"Fix the generated code. Preserve the user's requirements. Validation error: "+str(exc)[:350],extra,code[:18000],full)
            continue
        note='Sintaksis tekshirildi. Ishga tushirishdan oldin kodni ko‘rib chiqing.' if full else 'BotMakon tekshiruvidan o‘tdi.'
        if tested:note+=f' {tested} ta suhbat sinovi o‘tdi.'
        result.pop('trials',None)
        result['answer']+='\n\n'+('Xato tuzatildi. ' if attempt else '')+note
        return result

def new_chat(full=False):
    return dict(chat=[],versions=[],versionIndex=-1,currentPath='',engine='cloud',purpose='full' if full else 'host',draft='')

def history_page(u,page):
    rows=studio_threads(u,dict(op='threads'))['items']
    if not rows: return "Hozircha suhbat yo‘q. /ai orqali boshlang.",menu
    page=max(1,min(page,(len(rows)+7)//8))
    lines=['💬 Suhbatlaringiz','']
    for item in rows[(page-1)*8:page*8]:
        lines.append(item['title']+'\n/davom_'+item['key'].replace('-','')+'\n')
    if page>1: lines.append('/tarix_'+str(page-1)+'  ←')
    if page*8<len(rows): lines.append('/tarix_'+str(page+1)+'  →')
    return '\n'.join(lines),menu

def conversation(u,key):
    if not key:return dict(rev=0,data=new_chat())
    try:return studio_threads(u,dict(op='thread',uid=str(u),key=key))
    except HTTPException:fail('Suhbat topilmadi. /tarix')

def persist_turn(u,key,record):
    key=key or secrets.token_hex(16)
    try:studio_threads(u,dict(op='saveThread',uid=str(u),key=key,**record))
    except HTTPException as e:
        if e.status_code!=409:fail("Suhbatni saqlab bo‘lmadi.")
        return persist_turn(u,None,dict(rev=0,data=record['data']))
    return key

def active_version(data):
    i=data.get('versionIndex',-1)
    if type(i)==int and 0<=i<len(data['versions']):return data['versions'][i]
    return {}

async def ai_message(u,t,step,arg):
    if t=='/tarix' or t==menu[7] or re.fullmatch('/tarix_[0-9]{1,2}',t):
        pending.pop(u,None)
        return history_page(u,int(t[7:]) if t.startswith('/tarix_') else 1)
    if re.fullmatch(r'/davom_[a-f0-9]{32}',t):
        key=next((i['key'] for i in studio_threads(u,dict(op='threads'))['items'] if i['key'].replace('-','')==t[7:]),None)
        if not key:fail('Suhbat topilmadi. /tarix')
        data=conversation(u,key)['data']
        pending[u]=('ai',dict(key=key),time.time()+1800)
        last='\n'.join(('Siz' if m['role']=='user' else 'AI')+' · '+m['content'][:480] for m in data['chat'][-4:])
        if data.get('draft'):last+='\nQoralama · '+data['draft'][:320]
        return last+'\n\nDavom etish uchun yozing. Xabar va kod Groq’ga yuboriladi. Token yozmang.\n/kod · /versiyalar · /fayllar · /tarix',[]
    if re.fullmatch('/ai_([1-9]|10)',t):
        item=ideas[int(t[4:])-1]
        src=source(item)
        files=project_files(src,False,preview_bundle)
        data=new_chat()
        turns=[dict(role='user',content=item['name']+' botini tahrirlash'),dict(role='assistant',content=item['intro'])]
        data.update(chat=turns,versionIndex=0,currentPath='reply.py',versions=[dict(src=src,path='reply.py',files=files,error='',full=False,history=turns,diff='Asl shablon')])
        key=persist_turn(u,None,dict(rev=0,data=data))
        pending[u]=('ai',dict(key=key),time.time()+1800)
        return item['name']+' · v1 saqlandi. Nimasini o‘zgartiramiz? Xabar va kod Groq’ga yuboriladi. Token yozmang.\n/kod · /fayllar · /tarix',[]
    if t in ('/ai','/yangi','/mustaqil',menu[6]) or t.startswith('/ai '):
        if not intelligence.KEY:return "Qurilmada AI bilan ishlash uchun "+site+"/?ai=1",menu
        step,arg='ai',dict(key='',full=t=='/mustaqil')
        pending[u]=(step,arg,time.time()+1800)
        if not t.startswith('/ai '):
            return ('Mustaqil Python loyiha' if arg['full'] else 'BotMakon uchun yangi bot')+'\nG‘oyangizni yozing. Men kodni yozaman, tekshiraman va tahrirlaringizni saqlayman. Suhbat va kod Groq’ga yuboriladi. Token yozmang.\n/tarix · /mustaqil · /cancel',[]
        t=t[4:].strip()
    if step!='ai' or not t or t in menu or t=='🏠 Bosh menyu':return
    if t.startswith('/') and not re.fullmatch('/(kod|fayllar|ulash|versiyalar|v_[0-9]{1,4}|qism_[0-9]{1,3})',t):return
    key=arg['key']
    record=conversation(u,key)
    data=record['data']
    if not key and arg.get('full'):data['purpose']='full'
    full=data.get('purpose')=='full'
    prior=active_version(data)
    src=prior.get('src','')
    if t.startswith('/'):
        if not src:return 'Hali kod yo‘q. Bot vazifasini yozing.',[]
        if t=='/versiyalar':
            return '\n'.join(f"/v_{i+1}  {v.get('diff','')[:80]}" for i,v in enumerate(data['versions']))[-3500:],[]
        if t.startswith('/v_'):
            i=int(t[3:])-1
            if not 0<=i<len(data['versions']):fail("Bunday versiya yo‘q.")
            data.update(versionIndex=i,currentPath=data['versions'][i].get('path',''))
            arg['key']=persist_turn(u,key,record)
            return f"v{i+1} tanlandi. /kod yoki o‘zgartirishni yozing.",[]
        if t=='/kod' or t.startswith('/qism_'):
            n=1 if t=='/kod' else int(t[6:])
            part=src[(n-1)*1800:n*1800]
            if n<1 or not part:fail('Bunday qism yo‘q.')
            return part+(f'\n\n/qism_{n+1} — davomi' if n*1800<len(src) else '\n\n/fayllar — ZIP'),[]
        if t=='/fayllar':
            if await send_code(u,src,full):return None,[]
            return 'ZIP yuborilmadi. Mini App orqali yuklab oling.',[]
        if full:return 'Mustaqil Python loyiha. /fayllar bilan oling va README.md ni oching.',[]
        validate(src)
        pending[u]=('token',src,time.time()+300)
        return 'Endi yangi bot tokenini yuboring. /cancel',[]
    history=prior.get('history',data['chat'][-16:])
    response=await agent_turn(u,t,history,src,full)
    turns=[dict(role='user',content=t),dict(role='assistant',content=response['answer'])]
    data['chat'].extend(turns)
    follow=(history+turns)[-16:]
    code=response['code']
    changed=bool(code and code.strip()!=src.strip())
    if changed:
        files=project_files(code,full,preview_bundle)
        path='bot.py' if full else 'reply.py'
        data['versions'].append(dict(src=code,path=path,files=files,error='',full=full,history=follow,diff=f'{len(code.splitlines())} qator · {len(files)} ta fayl'))
        data.update(versionIndex=len(data['versions'])-1,currentPath=path)
    elif prior:prior['history']=follow
    saved=persist_turn(u,key,record)
    if pending.get(u,('',None))[1] is arg:pending[u]=('ai',dict(key=saved),time.time()+1800)
    text=response['answer']
    if key and saved!=key:text+='\nParallel tahrir alohida nusxada saqlandi.'
    if changed:
        text+='\n\nv'+str(len(data['versions']))+' · '+', '.join(files)
        if not full:text+='\nZIP ichida Telegram API modullari ham bor.'
        try:sent=await send_code(u,code,full)
        except ValueError:sent=False
        if not sent:text+='\nZIP uchun /fayllar ni bosing.'
    if src or code:text+='\n/kod · /fayllar · /versiyalar'+('' if full else ' · /ulash')
    return text+'\nDavom etish uchun yozing. /tarix · /yangi',[]

async def manage(m):
    u=m['from']['id']; t=m.get('text','').strip()
    step,arg,expiry=pending.get(u,('',None,0))
    if expiry<time.time(): step=''
    aliases={'Bot yaratish':0,'Botni serverga chiqarish':1,'Botlarim':2,'Saytga kirish':3,
             '/ideas':0,'/deploy':1,'/bots':2,'/panel':3,'/search':4,'/help':5}
    if t in aliases: t=menu[aliases[t]]
    if t in ('/kod','/fayllar','/versiyalar') and step!='ai':
        return "Oldingi suhbatni /tarix orqali tanlang yoki /ai bilan boshlang.",menu
    if t=='/zaxira':
        if not backup_time:return 'Zaxira hali tasdiqlanmadi. Keyin qayta tekshiring.',menu
        where='Alohida bazada' if backup_url else 'Asosiy bazaning ichida'
        when=time.strftime('%d.%m.%Y %H:%M',time.gmtime(backup_time+18000))
        return f'Zaxira tekshirilgan · {when} (Toshkent)\n{where}.\n\nMini App → Botlarim → Zaxira va ulanish orqali o‘z botingiz nusxasini olishingiz mumkin. /app',menu
    if t=='/app':
        pending.pop(u,None)
        return 'BotMakon Mini App orqali suhbatlar, kod va shablonlarni oching.',menu
    result=await ai_message(u,t,step,arg)
    if result is not None:return result
    if t=='/python':
        return "Tayyor .py yuklash — /deploy\n\nBUTTONS = ['Sanash']\ndef reply(text, state):\n    state['n'] = state.get('n', 0) + 1\n    return str(state['n'])\n\nOddiy TeleBot va aiogram matn handlerlari ham moslashtiriladi. Import va tashqi ulanish yopiq.",menu
    if t=='🏠 Bosh menyu' or t.startswith('/start '): t='/start'
    if t=='/id': return f"Sizning Telegram ID raqamingiz — {u}",menu
    if t=='/find':t=menu[4]
    if t.startswith('/find ') or (step=='search' and t and not t.startswith('/') and t not in menu):
        pending.pop(u,None)
        rows=search(t[6:] if t.startswith('/find ') else t)
        return ('\n'.join(f"/bot_{i['id']}  {i['name']}" for i in rows[:25]) or "Topilmadi. Masalan, /find kino"),menu
    if re.fullmatch(r'/sahifa_[0-9]{1,2}',t):
        pending.pop(u,None)
        return ideas_page(int(t.split('_')[1]))
    choice=re.fullmatch(r'/(bot|yarat|kod)_([0-9]{1,3})',t)
    if choice:
        op,num=choice.groups()
        if not 1<=int(num)<=len(ideas): return "1 dan 10 gacha tanlang.",menu
        idea=ideas[int(num)-1]
        src=source(idea)
        pending.pop(u,None)
        if op=='bot':
            return (f"✦ {idea['name']}\n{idea['intro']}\n\n"+'\n'.join(k for k,v in idea['buttons'])+
                    f"\n\n/ai_{num} — AI bilan tahrirlash\n/yarat_{num} — botni ulash\n/kod_{num} — to‘liq Python ZIP\n{site}/?idea={num} — tahrirlash",menu)
        if op=='kod':
            if await send_code(u,src): return None,[]
            return f"Faylni saytdan oling — {site}/?idea={num}",menu
        pending[u]=('token',src,time.time()+300)
        return f"{idea['name']} uchun yangi @BotFather tokenini 5 daqiqada yuboring. Platforma botni boshqaradi. /cancel",[]
    task=re.fullmatch(r'/(zip|stats|back|confirmback)_([0-9]{1,16})',t)
    if task:
        op,b=task.groups(); b=int(b)
        item=next((x for x in listing(u) if x['id']==b),None)
        if not item: fail("Bot topilmadi.")
        if op=='stats':
            return f"{item['name']} • v{item['v']}\n24 soatda {item['messages']} ta xabar\nKatalogda {item['catalog']} ta yozuv",menu
        if op=='zip':
            if await send_code(u,item['src']): return None,[]
            return f"Kodni saytdan oling — {site}",menu
        if op=='back':
            pending[u]=('back',(b,item['v']),time.time()+120)
            return f"Oldingi kodga qaytasizmi? Katalog saqlanadi.\n/confirmback_{b} yoki /cancel",[]
        if step!='back' or arg!=(b,item['v']): fail("Tasdiq eskirdi.")
        pending.pop(u,None)
        rollback(b,u)
        return "Oldingi versiya tiklandi.",menu
    if t in menu+['/start','/cancel','/panel']:
        pending.pop(u,None)
        if t==menu[0]: return ideas_page(1)
        if t==menu[4]:
            pending[u]=('search',None,time.time()+180)
            return "Qaysi botni istaysiz? Masalan, anime, restoran yoki ta’lim.",['🏠 Bosh menyu']
        if t==menu[5]:
            return ("/ideas — 10 shablon\n/find kino — izlash\n/kod_1 — to‘liq ZIP\n/deploy — reply.py yuklash\n/bots — botlar va statistika\n/panel — saytda kirish\n/id — Telegram ID\n/cancel — bekor qilish\n\nKatalog uchun o‘z botingizga /add Nomi | Tavsif yuboring. Video izohiga /add Nomi yozing. Faqat ulashish huquqiga ega materiallardan foydalaning.",menu)
        if t==menu[1]:
            pending[u]=('token',None,time.time()+300)
            return "O‘zingizga tegishli yangi bot tokenini yuboring. Platforma botni boshqaradi. /cancel",[]
        if t==menu[2]:
            items=listing(u)
            return '\n'.join(f"{x['name']} · v{x['v']} · {x['state']}\n/update_{x['id']}  /toggle_{x['id']}\n/stats_{x['id']}  /zip_{x['id']}  /back_{x['id']}\n" for x in items) or 'Hali bot yo‘q.',menu
        if t in (menu[3],'/panel'):
            code=secrets.token_urlsafe(18)
            codes[code]=(u,time.time()+180)
            return f"{site}\nBir martalik kirish kodi (3 daqiqa)\n{code}",menu
        return "✦  BotMakon  ·  Studio\n\nQanday bot yaratamiz? G‘oyangizni AI bilan ishlang yoki tayyor loyihadan boshlang.\n\n✨ /ai   Yangi suhbat\n📱 /app   Mini App va kod muharriri\n🗂 /tarix   Davom ettirish\n🧩 /ideas   10 ta Python loyiha\n\n/panel   Saytga kirish    ·    /help",menu
    if t in ('Anime','Kino','Do‘kon','FAQ') and step not in ('token','file'):
        pending[u]=('token',next((source(i) for i in ideas if i['name']==t),template(t)),time.time()+300)
        return "Yangi botingiz tokenini yuboring. Platforma uni boshqaradi. Bekor qilish /cancel",[]
    if re.fullmatch(r'/(update|toggle)_\d{1,16}',t):
        b=int(t.split('_')[1])
        if not any(x['id']==b for x in listing(u)): fail("Bot topilmadi.")
        if t.startswith('/toggle'):
            toggle(b,u)
            return 'Holat o‘zgardi.',menu
        pending[u]=('update',b,time.time()+300)
        return "Yangi .py faylini yuboring. Katalog va /save yozuvlari saqlanadi.",[]
    if step=='token':
        try: await api(master,'deleteMessage',chat_id=u,message_id=m['message_id'])
        except Exception: pass
        b,ident=await identify(t)
        if not arg:
            pending[u]=('file',(b,ident),time.time()+300)
            return "5 daqiqada tokensiz .py fayl yuboring. Mos formatlar uchun /python. Namuna\n"+template('Anime'),[]
        src=arg
    elif step in ('file','update'):
        if step=='file': b,ident=arg
        else: b,ident=arg,None
        src=t
        if 'document' in m:
            d=m['document']
            if not d.get('file_name','').lower().endswith('.py') or d.get('file_size',99999)>65536: fail("64 KB gacha .py kerak.")
            f=await api(master,'getFile',file_id=d['file_id'])
            r=await client.get(f"https://api.telegram.org/file/bot{master}/{f['file_path']}")
            src=r.content.decode('utf-8-sig')
    else: return "Menyudan tanlang.",menu
    v=await deploy(u,b,src,ident)
    pending.pop(u,None)
    return f"v{v} saqlandi. Botlarim orqali holatni tekshiring. Bot ichida /add Nomi | Havola bilan katalogni to‘ldiring.",menu
def toggle(b,u):
    if not q('UPDATE bots SET active=1-active WHERE id=? AND owner=?',(b,u)).rowcount: fail('Bot topilmadi.')
    status.pop(b,None)

def hook_url(b):
    return f'{site}/tg/{b}'

def hook_secret(b):
    return hmac.new(secret.encode(), f'webhook:{b}'.encode(), 'sha256').hexdigest()

async def bind(b,tok):
    await api(tok,'setWebhook',url=hook_url(b),secret_token=hook_secret(b),
              allowed_updates=['message'],max_connections=1)

async def deploy(u,b,src,ident=None):
    validate(src)
    if ident:
        if q("SELECT 1 FROM bots WHERE id=?",(b,)).fetchone(): fail("Bot avval ulangan. Yangilashni tanlang.")
        if q("SELECT count(*) FROM bots WHERE owner=?",(u,)).fetchone()[0]>=5: fail("Limit 5 ta bot.")
        await bind(b,ident[1])
    return publish(u,b,src,ident)

async def ai_smoke():
    # Once per database, with a fixed task only. Never transmit bot code or user data.
    if not intelligence.KEY or not dsn: return
    try:
        q("CREATE TABLE IF NOT EXISTS integration_checks(name TEXT PRIMARY KEY, result TEXT)")
        if not q("INSERT INTO integration_checks VALUES('groq_chat_v21','started') ON CONFLICT(name) DO NOTHING").rowcount: return
        one="Build a counter bot. Each message increments state count and returns just the number, starting at 1."
        two="Build a bot that returns the uppercase input text without other words."
        a=await intelligence.chat(client,one,[],'')
        b=await intelligence.chat(client,two,[],'')
        c=await intelligence.chat(client,'Add a /clear command that resets the counter and returns 0, retain the rest.',[dict(role='user',content=one),dict(role='assistant',content=a['answer'])],a['code'])
        n,state=runtime.execute(a['code'],'test',{})
        upper,_=runtime.execute(b['code'],'hello',{})
        zero,state=runtime.execute(c['code'],'/clear',state)
        after,_=runtime.execute(c['code'],'again',state)
        result='passed' if (n,upper,zero,after)==('1','HELLO','0','1') else 'unexpected output'
        q("UPDATE integration_checks SET result=? WHERE name='groq_chat_v21'",(result,))
        print("AI generation and isolated execution:",result,flush=True)
    except Exception as exc:
        print("AI startup check failed:",type(exc).__name__,flush=True)

async def install():
    global username
    while True:
        try:
            if not re.fullmatch(r'[0-9]{5,16}:[\w-]{25,100}',master,re.ASCII): fail("Token xato")
            me=await api(master,'getMe')
            info=await api(master,'getWebhookInfo')
            if info['url'] not in ('',hook_url(0)):
                print("BOT_TOKEN already has a different webhook. Use a new bot.",flush=True)
                return
            await bind(0,master)
            username=me['username']
            print("Telegram webhook ready",flush=True)
            try:
                commands=[('start','Bosh menyu'),('app','Mini App'),('tarix','AI suhbatlar'),('zaxira','Zaxira holati'),('mustaqil','Mustaqil Python loyiha'),('ai','AI bilan yaratish'),('python','Python fayl va misol'),('ideas','10 ta shablon'),('search','Shablon izlash'),('bots','Botlarim'),('panel','Saytga kirish'),('deploy','Serverga chiqarish'),('id','Telegram ID'),('help','Yordam'),('cancel','Bekor qilish')]
                await api(master,'setMyCommands',commands=[dict(command=k,description=v) for k,v in commands])
            except Exception: print("Menu update failed",flush=True)
            try:
                await api(master,'setChatMenuButton',menu_button={'type':'web_app','text':'BotMakon','web_app':{'url':site+'/mini?ai=1'}})
                print("Mini App menu ready",flush=True)
            except Exception: print('Mini App menu unavailable',flush=True)
            await ai_smoke()
            return
        except Exception:
            print("Telegram unavailable. Check BOT_TOKEN. Retrying.",flush=True)
            await asyncio.sleep(60)

backup_time=0
backup_url=os.getenv('BACKUP_DATABASE_URL')
async def scheduled_backup():
    global backup_time
    saved_generation=None
    while True:
        try:
            generation=storage.changes
            changed=saved_generation is not None and generation!=saved_generation
            if not backup_time or time.time()-backup_time>=3600 or changed:
                backup_time=await asyncio.to_thread(recovery.save_current,dsn,backup_url,changed)
                saved_generation=generation
            await asyncio.sleep(300)
        except Exception as exc:
            print('Backup failed:',type(exc).__name__,flush=True)
            await asyncio.sleep(300)

@asynccontextmanager
async def life(app):
    global client
    with runtime.workers():
        async with httpx.AsyncClient(timeout=12,trust_env=bool(master)) as client:
            job=asyncio.create_task(install()) if master else None
            copies=asyncio.create_task(scheduled_backup()) if dsn and vault else None
            try:
                yield
            finally:
                tasks=[t for t in (job,copies) if t]
                for t in tasks:t.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)
    
app=FastAPI(lifespan=life,docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware('http')
async def headers(request,call_next):
    protected=request.method=='POST' and (request.url.path=='/api' or request.url.path.startswith('/tg/'))
    if protected and not storage.begin_request():
        return JSONResponse({'detail':'Baza ko‘chirilmoqda. Birozdan so‘ng takrorlang.'},status_code=503)
    try:response=await call_next(request)
    finally:
        if protected:storage.end_request()
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
        'Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; form-action 'self'"})
    if request.url.path=='/mini':
        del response.headers['X-Frame-Options']
        response.headers['Content-Security-Policy']="default-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org; script-src 'self' https://telegram.org; style-src 'self' 'unsafe-inline'; base-uri 'none'; object-src 'none'; form-action 'self'"
    if request.url.path=='/assets/infer.js':
        response.headers['Content-Security-Policy']=("default-src 'none'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net blob:; "
            "connect-src https://cdn.jsdelivr.net https://huggingface.co https://*.huggingface.co https://*.hf.co blob:; worker-src 'self' blob:")
    return response

@app.get('/healthz')
async def health():
    try: q("SELECT 1").fetchone()
    except Exception: raise HTTPException(503)
    return {'ok':True,'storage':'postgres' if dsn else 'sqlite',
            'telegram':'ready' if username else ('pending' if master else 'missing_token'),'version':'3.0','backup':{'verified_at':backup_time or None,'external':bool(backup_url)},'migrated':bool(storage.target)}

app.mount("/assets",StaticFiles(directory="assets"),name="assets")

@app.get('/')
async def home():
    return HTMLResponse(Path('index.html').read_text(encoding='utf8'))

@app.get('/mini')
async def mini():
    html=Path('index.html').read_text(encoding='utf8')
    return HTMLResponse(html.replace('<script defer src="/assets/icons.js', '<script src="https://telegram.org/js/telegram-web-app.js?65"></script><script defer src="/assets/icons.js'))

def mini_identity(raw):
    from urllib.parse import parse_qsl
    try:
        if not master or not isinstance(raw,str) or not raw or len(raw)>8192:raise ValueError
        pairs=parse_qsl(raw,strict_parsing=True,keep_blank_values=True,max_num_fields=32)
        params=dict(pairs)
        if len(pairs)!=len(params):raise ValueError
        signature=params.pop('hash')
        key=hmac.digest(b'WebAppData',master.encode(),'sha256')
        body='\n'.join(k+'='+params[k] for k in sorted(params))
        if not hmac.compare_digest(hmac.new(key,body.encode(),'sha256').hexdigest(),signature):raise ValueError
        if not -30<=time.time()-int(params['auth_date'])<=600:raise ValueError
        uid=json.loads(params['user'])['id']
        if type(uid)!=int or not 0<uid<2**53:raise ValueError
        return uid
    except (KeyError,TypeError,ValueError,OverflowError):
        raise HTTPException(401,'Mini App’ni Telegram menyusidan qayta oching.') from None

@app.post('/mini/session')
async def mini_session(r:Request):
    if not site or r.headers.get('origin')!=site or r.headers.get('content-type')!='application/json':raise HTTPException(403)
    cleanup()
    u=mini_identity((await payload(r,12000)).get('initData'))
    if not allow(('mini',u),30,60):raise HTTPException(429)
    sid=secrets.token_urlsafe(32)
    sessions[sid]=(u,time.time()+3600)
    return dict(session=sid)

@app.get('/studio')
async def studio():
    return {'username':username,'ideas':ideas,'cloud':bool(intelligence.KEY)}

@app.get('/sdk/{module}')
async def sdk(module:str):
    if module not in ('client','models'):raise HTTPException(404)
    return Response(sdk_export.sdk_files()['telegram_api/'+module+'.py'],media_type='text/plain')

@app.post('/project')
async def project_export(request:Request):
    if request.headers.get('content-type')!='application/json': raise HTTPException(415)
    if not allow(('project',request.client.host),40,60): raise HTTPException(429)
    d=await payload(request,160000)
    src=d.get('src')
    if not isinstance(src,str) or not src.strip() or len(src.encode())>65536 or runtime.TOKEN.search(src): raise HTTPException(400,'Kod yoki maxfiy qiymatni tekshiring.')
    try:
        files=project_files(src,d.get('full') is True,preview_bundle)
        if d.get('zip'):
            if d.get('full') is not True:files=sdk_export.include_sdk(files)
            return Response(pack(files),media_type='application/zip')
        return files
    except (ValueError,RecursionError,OverflowError) as e: raise HTTPException(400,str(e)[:200])

@app.post('/build')
async def build(request:Request):
    if request.headers.get('content-type')!='application/json': raise HTTPException(415)
    if not allow(('build',request.client.host if request.client else ''),80,60): raise HTTPException(429,"Biroz kuting.")
    params=await payload(request,150000)
    try:
        src=params.get('src')
        if params.get('zip'):
            return Response(portable_zip(src),media_type='application/zip',
                            headers={'Content-Disposition':'attachment; filename="BotMakon.zip"'})
        if is_program(src):
            code,_,labels,adapted=runtime.prepare(src)
            state=params.get('state',{})
            text=params.get('text','/start')
            if not isinstance(text,str) or not isinstance(state,dict) or len(json.dumps(state))>8192: fail("Sinov qiymatlari xato.")
            msg,state=runtime.execute(src,text,state)
            return {'src':code,'buttons':keys(src),'program':True,'adapted':adapted,'msg':msg,'state':state}
        rules=check(src)
        return {'src':canonical(rules),'buttons':keys(src),'pairs':list(rules.items())}
    except (ValueError,TypeError,OverflowError) as e:
        raise HTTPException(400,str(e)[:200] if type(e) is ValueError else 'Kod xato.')

async def payload(request,limit):
    buf=bytearray()
    async for part in request.stream():
        if len(buf)+len(part)>limit: raise HTTPException(413)
        buf.extend(part)
    try:
        data=json.loads(buf)
        if not isinstance(data,dict): raise ValueError
        return data
    except Exception: raise HTTPException(400)

def cleanup():
    now=time.time()
    for pool in (codes,sessions,pending):
        for key,val in list(pool.items()):
            if val[-1]<now: pool.pop(key,None)

dialog_steps=OrderedDict()
async def child(b,tok,m):
    u=m['from']['id']
    text=m.get('text','').strip()
    caption=m.get('caption','').strip()
    owner=q('SELECT owner FROM bots WHERE id=?',(b,)).fetchone()[0]
    cfg=config(b)
    staff=u==owner or u in cfg['admins']
    if text=='/id': return str(u)
    if text=='/admin':
        if not staff: return "Admin huquqi yo‘q."
        return controls.panel(cfg,q('SELECT count(*) FROM entries WHERE bot=? AND person=0',(b,)).fetchone()[0],u==owner)
    if text.split(' ')[0] in ('/admin_add','/admin_del','/kanal','/kanal_del'):
        if u!=owner: return "Faqat bot egasi sozlay oladi."
        await set_controls(b,u,**controls.change(text,cfg))
        return 'Saqlandi. /admin'
    if not staff:
        missing=await missing_channels(cfg,tok,u)
        if missing: return controls.join_message(missing)
    if text=='/tekshir': text='/start'
    if text=='/reset':
        q('DELETE FROM conversations WHERE bot=? AND person=?',(b,u))
        return 'Suhbat holati tozalandi. /start'
    if m.get('video') and caption.startswith('/add '):
        if not staff: return 'Bu amal faqat bot egasi uchun.'
        key=caption[5:].strip().casefold()
        if not 1<=len(key)<=60 or key.startswith('/'): return 'Video izohiga /add Nomi yozing.'
        with transaction():
            put(b,0,key,'Video')
            q("INSERT INTO videos VALUES(?,?,?) ON CONFLICT(bot,title) DO UPDATE SET file_id=excluded.file_id",(b,key,m['video']['file_id']))
        return 'Video katalogga qo‘shildi.'
    src=q('SELECT src FROM versions WHERE bot=? ORDER BY v DESC LIMIT 1',(b,)).fetchone()[0]
    labels=keys(src)
    if text in ('/tasdiq','/bekor') and is_program(src):
        row=q('SELECT value FROM conversations WHERE bot=? AND person=?',(b,u)).fetchone()
        if not row:return 'Tasdiqlanadigan so‘rov yo‘q.'
        state=json.loads(row[0])
        note,receipt=controls.confirm_request(state,text)
        if receipt and not allow(('mail',b,u),3,300):return '5 daqiqadan keyin qayta urinib ko‘ring.'
        after=json.dumps(state)
        if not q('UPDATE conversations SET value=? WHERE bot=? AND person=? AND value=?',(after,b,u,row[0])).rowcount:return 'So‘rov o‘zgardi. Tekshirib ko‘ring.'
        if receipt:
            try:await api(tok,'sendMessage',chat_id=owner,text=f'📩 So‘rov · ID {u}\n'+receipt,link_preview_options={'is_disabled':True})
            except ValueError:
                q('UPDATE conversations SET value=? WHERE bot=? AND person=? AND value=?',(row[0],b,u,after))
                return 'Yetkazilmadi. /tasdiq bilan qayta urinib ko‘ring.'
        return note
    prev,until=dialog_steps.pop((b,u),('',0))
    text,prompt,mode=controls.action(text,labels,prev if until>time.time() else '')
    if mode:
        if len(dialog_steps)>4000: dialog_steps.popitem(last=False)
        dialog_steps[b,u]=(mode,time.time()+180)
        return prompt
    if not is_program(src):
        additions=dict(legacy.get(tuple(k for k in check(src) if k not in (None,'/start','/yordam')),[]))
        if text in additions:return additions[text]
    if text in ('/katalog','/random') and not q('SELECT 1 FROM entries WHERE bot=? AND person=0 LIMIT 1',(b,)).fetchone():
        if '🎥 Film izlash' in labels:return answer(b,u,'🎦 Filmlar' if text=='/katalog' else '🍿 Bugungi film')
        if text=='/katalog' and labels and labels[0] in ('🛍 Mahsulotlar','🍽 Taomlar'):return answer(b,u,labels[0])
        if text=='/random' and '🎞 Film topish' in labels:
            return secrets.choice(legacy[('🎞 Film topish','🍿 Kechki tanlov')])[1]
        return controls.empty_hint(labels)
    if text.startswith('/find '):
        key=text[6:].strip().casefold()
        hits=[k for k, in q('SELECT key FROM entries WHERE bot=? AND person=0 ORDER BY key',(b,)) if key in k]
        if not hits and '🎥 Film izlash' in labels:return answer(b,u,key)
        if not hits: return 'Topilmadi. /find bilan yana qidiring yoki /xabar orqali so‘rang.'
        if len(hits)>1 and key not in hits: return 'Kerakli nomni yozing:\n'+'\n'.join(hits)[:3000]
        text=key if key in hits else hits[0]
        if text.startswith('/'):return 'Nom / bilan boshlanmasin.'
    if text.startswith('/xabar '):
        if not allow(('mail',b,u),3,300): return "5 daqiqadan keyin qayta urinib ko‘ring."
        owner=q('SELECT owner FROM bots WHERE id=?',(b,)).fetchone()[0]
        await api(tok,'sendMessage',chat_id=owner,text=f"📩 Murojaat · ID {u}\n"+text[7:][:1500],link_preview_options={'is_disabled':True})
        return "Bot egasiga yuborildi."
    if text=='/random':
        row=q("SELECT key FROM entries WHERE bot=? AND person=0 ORDER BY random() LIMIT 1",(b,)).fetchone()
        if row: text=row[0]
    if text and not text.startswith('/'):
        video=q("SELECT file_id FROM videos WHERE bot=? AND title=?",(b,text.casefold())).fetchone()
        if video:
            await api(tok,'sendVideo',chat_id=u,video=video[0],caption=text[:60])
            return None
    return answer(b,u,text)

@app.post('/tg/{b}')
async def webhook(b:int,r:Request):
    auth=r.headers.get('x-telegram-bot-api-secret-token','')
    if not master or not secret or not hmac.compare_digest(auth.encode(),hook_secret(b).encode()): raise HTTPException(403)
    update=await payload(r,256000)
    m=update.get('message',{})
    if m.get('chat',{}).get('type')!='private' or m.get('from',{}).get('is_bot'): return True
    u=m['from']['id']
    if m['chat']['id']!=u: return True
    tok=master
    if b:
        row=q('SELECT token,active FROM bots WHERE id=?',(b,)).fetchone()
        if not row or not row[1]: return True
        tok=vault.decrypt(row[0]).decode()
    cleanup()
    event=update['update_id']
    if event%50==0: q('DELETE FROM delivery WHERE received<?',(int(time.time())-172800,))
    if not q("INSERT INTO delivery VALUES(?,?,?) ON CONFLICT(bot,event) DO NOTHING",(b,event,int(time.time()))).rowcount: return True
    try:
        if b:
            msg=await child(b,tok,m)
            buttons=['/tekshir'] if msg and '/tekshir' in msg else keys(q('SELECT src FROM versions WHERE bot=? ORDER BY v DESC LIMIT 1',(b,)).fetchone()[0])
        else: msg,buttons=await manage(m)
    except ValueError as exc:
        msg,buttons=str(exc)[:200] if type(exc) is ValueError else 'Fayl formati noto‘g‘ri.',[] if b else menu
    except Exception:
        msg,buttons='So‘rov bajarilmadi. Qayta urinib ko‘ring.',[] if b else menu
    if msg:
        markup=controls.keyboard(buttons)
        if not b and buttons==menu:
            markup=controls.keyboard([menu[i] for i in (6,7,0,2,1,3,4,5)])
            markup['input_field_placeholder']='Loyiha yoki AI suhbatni tanlang'
        if not b and pending.get(u,('',))[0]=='ai' and not buttons:
            links=['/kod','/versiyalar','/fayllar','/tarix'] if '/kod' in msg else ['/tarix','/yangi','/cancel']
            markup=controls.keyboard(links)
            markup['input_field_placeholder']='G‘oyangizni yoki o‘zgarishni yozing…'
        if not b and m.get('text')=='/app':
            markup={'inline_keyboard':[[dict(text='✦  BotMakon Studio',style='primary',web_app={'url':site+'/mini?ai=1'})]]}
        try:
            await api(tok,'sendMessage',chat_id=u,text=msg,reply_markup=markup,link_preview_options={'is_disabled':True})
            status.pop(b,None)
        except Exception:
            status[b]='Xabar yuborilmadi'
    return True

def backup(b,u):
    row=q('SELECT name FROM bots WHERE id=? AND owner=?',(b,u)).fetchone()
    if not row: fail("Bot topilmadi.")
    blob={'bot':b,'owner':u,
          'src':q('SELECT src FROM versions WHERE bot=? ORDER BY v DESC LIMIT 1',(b,)).fetchone()[0],
          'entries':q('SELECT person,key,value FROM entries WHERE bot=? LIMIT 20001',(b,)).fetchall(),
          'states':q('SELECT person,value FROM conversations WHERE bot=? LIMIT 20001',(b,)).fetchall(),
          'videos':q('SELECT title,file_id FROM videos WHERE bot=?',(b,)).fetchall()}
    raw=json.dumps(blob,ensure_ascii=False).encode()
    if len(blob['states'])>20000 or len(blob['entries'])>20000 or len(raw)>5000000: fail("Nusxa juda katta. PostgreSQL eksportidan foydalaning.")
    return vault.encrypt(raw).decode()

def restore(b,u,data):
    if not q('SELECT 1 FROM bots WHERE id=? AND owner=?',(b,u)).fetchone(): fail("Bot topilmadi.")
    try: blob=json.loads(vault.decrypt(data.encode()))
    except Exception: fail("Nusxa yaroqsiz yoki DATA_KEY boshqa.")
    if blob.get('owner')!=u or blob.get('bot')!=b: fail("Nusxa boshqa botga tegishli.")
    validate(blob['src'])
    with transaction():
        v=q("SELECT max(v) FROM versions WHERE bot=?",(b,)).fetchone()[0]+1
        q('INSERT INTO versions VALUES(?,?,?)',(b,v,blob['src']))
        for uid,value in blob.get('states',[]):
            q("INSERT INTO conversations VALUES(?,?,?) ON CONFLICT(bot,person) DO NOTHING",(b,uid,value))
        videos=dict(blob['videos'])
        for person,k,value in blob['entries']:
            added=q('INSERT INTO entries VALUES(?,?,?,?) ON CONFLICT(bot,person,key) DO NOTHING',(b,person,k,value)).rowcount
            if added and not person and k in videos: q('INSERT INTO videos VALUES(?,?,?)',(b,k,videos[k]))

def rollback(b,u):
    row=q("SELECT src FROM versions JOIN bots ON id=bot WHERE id=? AND owner=? ORDER BY v DESC LIMIT 1 OFFSET 1",(b,u)).fetchone()
    if not row: fail("Oldingi versiya yo‘q.")
    publish(u,b,row[0])

def studio_threads(u,d):
    op=d['op']
    if op=='threads':
        rows=q("SELECT tid,rev,updated,title FROM studio_threads WHERE owner=? ORDER BY updated DESC",(u,)).fetchall()
        return dict(uid=str(u),items=[dict(key=k,rev=r,at=t,title=vault.decrypt(bytes(s)).decode()) for k,r,t,s in rows])
    key=d.get('key')
    if d.get('uid')!=str(u) or not isinstance(key,str) or not re.fullmatch('[a-f0-9-]{32,36}',key):
        raise HTTPException(403,'Hisob yoki suhbat o‘zgardi.')
    if op=='thread':
        row=q('SELECT rev,body FROM studio_threads WHERE owner=? AND tid=?',(u,key)).fetchone()
        if not row: raise HTTPException(404,'Suhbat topilmadi.')
        return dict(rev=row[0],data=json.loads(vault.decrypt(bytes(row[1]))))
    rev,data=d.get('rev'),d.get('data')
    if type(rev)!=int or not 0<=rev<2**53 or not isinstance(data,dict): fail('Noto‘g‘ri suhbat.')
    chat,versions,draft=data.get('chat'),data.get('versions'),data.get('draft')
    if (not isinstance(chat,list) or not isinstance(versions,list) or not isinstance(draft,str)
        or any(not isinstance(m,dict) or m.get('role') not in ('user','assistant')
               or not isinstance(m.get('content'),str) for m in chat)
        or any(not isinstance(v,dict) or not isinstance(v.get('src'),str)
               or not isinstance(v.get('files'),dict) for v in versions)):
        fail('Suhbat formati xato.')
    body=json.dumps(data,ensure_ascii=False,separators=(',',':'))
    if len(body.encode())>4000000: fail('Suhbat hajmi 4 MB dan oshdi. ZIP oling va yangi suhbat oching.')
    if runtime.TOKEN.search(body): fail('Token yoki kalitni olib tashlang.')
    if not allow(('sync',u),120,60): fail('Bir daqiqadan keyin qayta saqlang.')
    title=' '.join((chat[0]['content'] if chat else draft).split())[:90] or 'Qoralama'
    now=int(time.time()*1000)
    values=(now,vault.encrypt(title.encode()),vault.encrypt(body.encode()),u,key)
    with transaction():
        if not rev:
            if q('SELECT count(*) FROM studio_threads WHERE owner=?',(u,)).fetchone()[0]>=500:
                fail('500 ta suhbat chegarasiga yetdingiz.')
            saved=q('INSERT INTO studio_threads(updated,title,body,owner,tid,rev) VALUES(?,?,?,?,?,1) ON CONFLICT(owner,tid) DO NOTHING',values)
        else:
            saved=q('UPDATE studio_threads SET updated=?,title=?,body=?,rev=rev+1 WHERE owner=? AND tid=? AND rev=?',values+(rev,))
        if not saved.rowcount: raise HTTPException(409,'Boshqa qurilmada o‘zgarish bor.')
    return dict(key=key,rev=rev+1,title=title,at=now)

@app.post('/api')
async def endpoint(r:Request):
    if not master or not site or r.headers.get('origin')!=site or r.headers.get('content-type')!='application/json': raise HTTPException(403)
    cleanup()
    sid=r.headers.get('x-mini-session') or r.cookies.get('__Host-bm')
    u,end=sessions.get(sid,(None,0))
    d=await payload(r,7000000 if u else 2000)
    op=d.get('op')
    if op=='login':
        code=d.get('code')
        if not isinstance(code,str): raise HTTPException(401)
        u,end=codes.pop(code,(None,0))
        if end<time.time(): raise HTTPException(401)
        sid=secrets.token_urlsafe(32)
        sessions[sid]=(u,time.time()+3600)
        resp=JSONResponse(listing(u))
        resp.set_cookie('__Host-bm',sid,secure=True,httponly=True,samesite='strict',max_age=3600)
        return resp
    if end<time.time(): raise HTTPException(401)
    try:
        if op in ('threads','thread','saveThread'): return studio_threads(u,d)
        if op=='logout':
            sessions.pop(sid,None)
            resp=JSONResponse([])
            resp.delete_cookie('__Host-bm',secure=True,httponly=True,samesite='strict')
            return resp
        b=d.get('id',0)
        if type(b)!=int or not 0<=b<2**53: fail('ID xato.')
        if op=='save':
            src=d['src']; validate(src)
            if b:
                if 'v' in d and q("SELECT max(v) FROM versions WHERE bot=?",(b,)).fetchone()[0]!=d['v']: fail("Bot o‘zgardi. Sahifani yangilang.")
                publish(u,b,src)
            else:
                b,ident=await identify(d['token'])
                await deploy(u,b,src,ident)
        elif op=='chat':
            return await agent_turn(u,d['prompt'],d.get('history',[]),d.get('src',''),d.get('full') is True)
        elif op=='generate':
            if not allow(('ai',u),3,300) or not allow('cloud',20,3600): fail('AI limiti tugadi.')
            return {'src':await intelligence.generate(client,d['prompt'],d.get('full') is True)}
        elif op in ('controls','configure'):
            if not q("SELECT 1 FROM bots WHERE id=? AND owner=?",(b,u)).fetchone(): fail("Bot topilmadi.")
            if op=='controls': return config(b)
            return await set_controls(b,u,d['admins'],d['channels'])
        elif op=='toggle': toggle(b,u)
        elif op=='backup': return {'data':backup(b,u)}
        elif op=='restore': restore(b,u,d['data'])
        elif op=='rollback': rollback(b,u)
        elif op in ('history','catalog','put','remove'):
            if not q('SELECT 1 FROM bots WHERE id=? AND owner=?',(b,u)).fetchone(): fail('Bot topilmadi.')
            if op=='history':
                return [dict(v=v,src=s) for v,s in q("SELECT v,src FROM versions WHERE bot=? ORDER BY v DESC",(b,))]
            if op in ('put','remove'):
                key=d['key'].strip().casefold()
                if not 1<=len(key)<=60 or key.startswith('/') or '|' in key: fail('Nomi xato.')
                if op=='remove': remove(b,0,key)
                else:
                    val=d['value'].strip()
                    if not 1<=len(val)<=1800: fail('Tavsif 1–1800 belgidan iborat bo‘lsin.')
                    answer(b,u,f'/add {key}|{val}')
            return [dict(key=k,value=v) for k,v in q("SELECT key,value FROM entries WHERE bot=? AND person=0 ORDER BY key",(b,))]
        elif op=='reconnect':
            if not q('SELECT 1 FROM bots WHERE id=? AND owner=?',(b,u)).fetchone(): fail("Bot topilmadi.")
            bid,(name,tok)=await identify(d['token'])
            if bid!=b: fail("Token boshqa botga tegishli.")
            await bind(b,tok)
            q("UPDATE bots SET name=?,token=? WHERE id=? AND owner=?",(name,vault.encrypt(tok.encode()),b,u))
        elif op!='list': fail("Buyruq topilmadi.")
        return listing(u)
    except HTTPException: raise
    except ValueError as e: raise HTTPException(400,str(e)[:180] if type(e) is ValueError else "Noto‘g‘ri qiymat.")
    except Exception: raise HTTPException(400,"So‘rov bajarilmadi.")

if __name__=='__main__':
    uvicorn.run(app,host='0.0.0.0' if master or os.getenv('RENDER') else '127.0.0.1',
                port=int(os.getenv('PORT',8000)),access_log=False)
