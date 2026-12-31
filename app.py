import os,sqlite3,ast,asyncio,time,secrets,re,logging
from pathlib import Path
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
def check(src):
    bad="Faqat namunadagi if text == ... va return qatorlaridan foydalaning."
    if not isinstance(src,str) or len(src.encode())>16384 or len(src.splitlines())>200:
        fail("Kod 16 KB va 200 qatordan oshmasin.")
    if any(len(line.encode())>6000 for line in src.splitlines()) or re.search(r"\d{5,16}:[a-zA-Z0-9_-]{25,}",src):
        fail("Kodda token yoki juda uzun qator bor. Tokenni koddan olib tashlang.")
    try:
        tree=ast.parse(src)
        if not (len(tree.body)==1): fail(bad)
        f=tree.body[0]
        if not (isinstance(f,ast.FunctionDef) and f.name=='reply' and not f.decorator_list and not f.returns): fail(bad)
        if not (ast.dump(f.args)==ast.dump(ast.parse('def reply(text): pass').body[0].args)): fail(bad)
        def string(x):
            if not (isinstance(x,ast.Constant) and type(x.value)==str and 0<len(x.value.strip()) and len(x.value)<=1800): fail(bad)
            if "\x00" in x.value: fail(bad)
            x.value.encode()
            return x.value
        rules={}
        for block in f.body[:-1]:
            if not (isinstance(block,ast.If) and not block.orelse and len(block.body)==1): fail(bad)
            c=block.test
            if not (isinstance(c,ast.Compare) and isinstance(c.left,ast.Name) and c.left.id=='text'): fail(bad)
            if not (len(c.ops)==1 and isinstance(c.ops[0],ast.Eq) and isinstance(block.body[0],ast.Return)): fail(bad)
            k=string(c.comparators[0])
            if k in rules: fail(bad)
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
def publish(owner,b,src,identity=None):
    check(src)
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
        q('DELETE FROM versions WHERE bot=? AND v<=?',(b,v-20))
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
    rules=check(src)
    if t.startswith('/add ') and user==owner:
        key,sep,val=t[5:].partition('|')
        if not sep or not key.strip() or not val.strip() or len(key)>60: return '/add Nomi | Tavsif yoki havola'
        with transaction():
            put(b,0,key.strip().casefold(),val.strip()[:1800])
            q("DELETE FROM videos WHERE bot=? AND title=?",(b,key.strip().casefold()))
        return "Katalogga qo‘shildi."
    if t.startswith('/save ') and t[6:].strip():
        put(b,user,t[6:][:80],t[6:][:500])
        return "Saqlandi."
    if t.startswith('/del ') and user==owner: return remove(b,0,t[5:].strip().casefold())
    if t.startswith('/forget '): return remove(b,user,t[8:].strip()[:80])
    if t.startswith('/find '):
        query=t[6:].strip().casefold()
        return '\n'.join(k for k, in q("SELECT key FROM entries WHERE bot=? AND person=0 ORDER BY key",(b,)) if query in k)[:1900] or "Topilmadi."
    if t in ('/list','/katalog'):
        return '\n'.join(x[0] for x in q('SELECT CASE WHEN person=0 THEN key ELSE value END FROM entries WHERE bot=? AND person=? ORDER BY key LIMIT 50',(b,user if t=='/list' else 0)))[:1900] or "Hozircha bo‘sh."
    match=q('SELECT value FROM entries WHERE bot=? AND person=0 AND key=?',(b,t.casefold())).fetchone()
    return rules.get(t,match[0] if match else rules[None])
sessions={}; codes={}; pending={}; status={}; username=''
def listing(u):
    return [dict(id=b,name=n,v=v,src=s,state=status.get(b,'Ulangan') if a else 'To‘xtagan') for b,n,v,s,a in q('SELECT id,name,v,src,active FROM bots JOIN versions ON bot=id WHERE owner=? AND v=(SELECT max(v) FROM versions WHERE bot=id)',(u,))]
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
menu=['Bot yaratish','Botni serverga chiqarish','Botlarim','Saytga kirish']
async def manage(m):
    u=m['from']['id']; t=m.get('text','').strip()
    step,arg,expiry=pending.get(u,('',None,0))
    if expiry<time.time(): step=''
    if t in menu+['/start','/cancel','/panel']:
        pending.pop(u,None)
        if t=='Bot yaratish': return 'Shablonni tanlang.', ['Anime','Kino','Do‘kon','FAQ']
        if t==menu[1]:
            pending[u]=('token',None,time.time()+300)
            return "O‘zingizga tegishli yangi bot tokenini yuboring. Platforma botni boshqaradi. /cancel",[]
        if t==menu[2]:
            items=listing(u)
            return '\n'.join(f"{x['name']} · v{x['v']} · {x['state']}\n/update_{x['id']}  /toggle_{x['id']}" for x in items) or 'Hali bot yo‘q.',menu
        if t in (menu[3],'/panel'):
            code=secrets.token_urlsafe(18)
            codes[code]=(u,time.time()+180)
            return f"{site}\nBir martalik kirish kodi (3 daqiqa)\n{code}",menu
        return "BotMakon • Bot yarating yoki .py namunasini yuklang. Faqat o‘zingizga tegishli bot va materiallardan foydalaning. /panel — sayt.",menu
    if t in ('Anime','Kino','Do‘kon','FAQ'):
        pending[u]=('token',template(t),time.time()+300)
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
            return "5 daqiqada .py fayl yuboring yoki namunani tahrirlab jo‘nating.\n"+template('Anime'),[]
        src=arg
    elif step in ('file','update'):
        if step=='file': b,ident=arg
        else: b,ident=arg,None
        src=t
        if 'document' in m:
            d=m['document']
            if not d.get('file_name','').endswith('.py') or d.get('file_size',99999)>16384: fail("16 KB gacha .py kerak.")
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
    check(src)
    if ident:
        if q("SELECT 1 FROM bots WHERE id=?",(b,)).fetchone(): fail("Bot avval ulangan. Yangilashni tanlang.")
        if q("SELECT count(*) FROM bots WHERE owner=?",(u,)).fetchone()[0]>=5: fail("Limit 5 ta bot.")
        await bind(b,ident[1])
    return publish(u,b,src,ident)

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
            return
        except Exception:
            print("Telegram unavailable. Check BOT_TOKEN. Retrying.",flush=True)
            await asyncio.sleep(60)

@asynccontextmanager
async def life(app):
    global client
    async with httpx.AsyncClient(timeout=12,trust_env=bool(master)) as client:
        job=asyncio.create_task(install()) if master else None
        try:
            yield
        finally:
            if job:
                job.cancel()
                await asyncio.gather(job,return_exceptions=True)

app=FastAPI(lifespan=life,docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware('http')
async def headers(request,call_next):
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
        'Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; object-src 'none'; form-action 'self'"})
    return response

@app.get('/healthz')
async def health():
    try: q("SELECT 1").fetchone()
    except Exception: raise HTTPException(503)
    return {'ok':True,'storage':'postgres' if dsn else 'sqlite',
            'telegram':'ready' if username else ('pending' if master else 'missing_token'),'version':'0.2'}

@app.get('/')
async def home():
    page=Path('index.html').read_text(encoding='utf8')
    return HTMLResponse(page.replace('const demo=true','const demo='+str(not username).lower()).replace('BOT_USERNAME',username))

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

async def child(b,tok,m):
    u=m['from']['id']
    text=m.get('text','').strip()
    caption=m.get('caption','').strip()
    if m.get('video') and caption.startswith('/add '):
        if not q('SELECT 1 FROM bots WHERE id=? AND owner=?',(b,u)).fetchone(): return 'Bu amal faqat bot egasi uchun.'
        key=caption[5:].strip().casefold()
        if not 1<=len(key)<=60 or key.startswith('/'): return 'Video izohiga /add Nomi yozing.'
        with transaction():
            put(b,0,key,'Video')
            q("INSERT INTO videos VALUES(?,?,?) ON CONFLICT(bot,title) DO UPDATE SET file_id=excluded.file_id",(b,key,m['video']['file_id']))
        return 'Video katalogga qo‘shildi.'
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
        if b: msg,buttons=await child(b,tok,m),[]
        else: msg,buttons=await manage(m)
    except ValueError as exc:
        msg,buttons=str(exc)[:200] if type(exc) is ValueError else 'Fayl formati noto‘g‘ri.',[] if b else menu
    except Exception:
        msg,buttons='So‘rov bajarilmadi. Qayta urinib ko‘ring.',[] if b else menu
    if msg:
        markup={'keyboard':[[x] for x in buttons],'resize_keyboard':True} if buttons else {'remove_keyboard':True}
        try:
            await api(tok,'sendMessage',chat_id=u,text=msg,reply_markup=markup,link_preview_options={'is_disabled':True})
            status.pop(b,None)
        except Exception: status[b]='Xabar yuborilmadi'
    return True

def backup(b,u):
    row=q('SELECT name FROM bots WHERE id=? AND owner=?',(b,u)).fetchone()
    if not row: fail("Bot topilmadi.")
    blob={'bot':b,'owner':u,
          'src':q('SELECT src FROM versions WHERE bot=? ORDER BY v DESC LIMIT 1',(b,)).fetchone()[0],
          'entries':q('SELECT person,key,value FROM entries WHERE bot=? LIMIT 20001',(b,)).fetchall(),
          'videos':q('SELECT title,file_id FROM videos WHERE bot=?',(b,)).fetchall()}
    raw=json.dumps(blob,ensure_ascii=False).encode()
    if len(blob['entries'])>20000 or len(raw)>5000000: fail("Nusxa juda katta. PostgreSQL eksportidan foydalaning.")
    return vault.encrypt(raw).decode()

def restore(b,u,data):
    if not q('SELECT 1 FROM bots WHERE id=? AND owner=?',(b,u)).fetchone(): fail("Bot topilmadi.")
    try: blob=json.loads(vault.decrypt(data.encode()))
    except Exception: fail("Nusxa yaroqsiz yoki DATA_KEY boshqa.")
    if blob.get('owner')!=u or blob.get('bot')!=b: fail("Nusxa boshqa botga tegishli.")
    check(blob['src'])
    with transaction():
        v=q("SELECT max(v) FROM versions WHERE bot=?",(b,)).fetchone()[0]+1
        q('INSERT INTO versions VALUES(?,?,?)',(b,v,blob['src']))
        q('DELETE FROM versions WHERE bot=? AND v<=?',(b,v-20))
        videos=dict(blob['videos'])
        for person,k,value in blob['entries']:
            added=q('INSERT INTO entries VALUES(?,?,?,?) ON CONFLICT(bot,person,key) DO NOTHING',(b,person,k,value)).rowcount
            if added and not person and k in videos: q('INSERT INTO videos VALUES(?,?,?)',(b,k,videos[k]))

@app.post('/api')
async def endpoint(r:Request):
    if not master or not site or r.headers.get('origin')!=site or r.headers.get('content-type')!='application/json': raise HTTPException(403)
    cleanup()
    sid=r.cookies.get('__Host-bm')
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
        if op=='logout':
            sessions.pop(sid,None)
            resp=JSONResponse([])
            resp.delete_cookie('__Host-bm',secure=True,httponly=True,samesite='strict')
            return resp
        b=d.get('id',0)
        if type(b)!=int or not 0<=b<2**53: fail('ID xato.')
        if op=='save':
            src=d['src']; check(src)
            if b:
                if 'v' in d and q("SELECT max(v) FROM versions WHERE bot=?",(b,)).fetchone()[0]!=d['v']: fail("Bot o‘zgardi. Sahifani yangilang.")
                publish(u,b,src)
            else:
                b,ident=await identify(d['token'])
                await deploy(u,b,src,ident)
        elif op=='toggle': toggle(b,u)
        elif op=='backup': return {'data':backup(b,u)}
        elif op=='restore': restore(b,u,d['data'])
        elif op=='rollback':
            row=q("SELECT src FROM versions JOIN bots ON id=bot WHERE id=? AND owner=? ORDER BY v DESC LIMIT 1 OFFSET 1",(b,u)).fetchone()
            if not row: fail("Oldingi versiya yo‘q.")
            publish(u,b,row[0])
        elif op=='reconnect':
            if not q('SELECT 1 FROM bots WHERE id=? AND owner=?',(b,u)).fetchone(): fail("Bot topilmadi.")
            bid,(name,tok)=await identify(d['token'])
            if bid!=b: fail("Token boshqa botga tegishli.")
            await bind(b,tok)
            q("UPDATE bots SET name=?,token=? WHERE id=? AND owner=?",(name,vault.encrypt(tok.encode()),b,u))
        elif op!='list': fail("Buyruq topilmadi.")
        return listing(u)
    except ValueError as e: raise HTTPException(400,str(e)[:180] if type(e) is ValueError else "Noto‘g‘ri qiymat.")
    except Exception: raise HTTPException(400,"So‘rov bajarilmadi.")

if __name__=='__main__':
    uvicorn.run(app,host='0.0.0.0' if master or os.getenv('RENDER') else '127.0.0.1',
                port=int(os.getenv('PORT',8000)),access_log=False)
