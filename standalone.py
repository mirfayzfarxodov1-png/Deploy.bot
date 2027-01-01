"""BotMakon • Python 3.10+ • SQLite.
BOT_TOKEN va OWNER_ID muhit o‘zgaruvchilarini o‘rnating.
BotMakon webhooki ulangan bo‘lsa, boshqa bot tokenini tanlang.
"""
import json
import controls
PROGRAM = None
EXTRA_BUTTONS = []
import os
import sqlite3
import time
import urllib.request
from telegram_api import Telegram
from telegram_api.models import User

RULES = {}  # generated
DEFAULT = "Menyudan tanlang."
TOKEN = os.getenv("BOT_TOKEN", "")
OWNER = int(os.getenv("OWNER_ID", "0"))
DB = None

def call(method, **args):
    url = "https://api.telegram.org/bot" + TOKEN + "/" + method
    req = urllib.request.Request(url, json.dumps(args).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as response:
        data = json.load(response)
    if not data.get("ok"):
        raise RuntimeError(method)
    return data["result"]

telegram=Telegram(call)

def start_db(path):
    global DB
    DB = sqlite3.connect(path)
    DB.executescript("""
        CREATE TABLE IF NOT EXISTS items(
        person INTEGER, name TEXT, val TEXT, video TEXT, PRIMARY KEY(person,name));
        CREATE TABLE IF NOT EXISTS preferences(id INTEGER PRIMARY KEY, config TEXT);
        CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS progress(id INTEGER PRIMARY KEY, next_id INTEGER);
        INSERT OR IGNORE INTO progress VALUES(1,0);
    """)

STEPS={}
def keyboard():
    labels = EXTRA_BUTTONS[:] or [k for k in RULES if k not in ("/start", "/yordam") and len(k)<=64][:20]
    labels += list(controls.ACTIONS)
    return controls.keyboard(labels)

def process(msg):
    user = msg["from"]["id"]
    t = msg.get("text","").strip()
    video = msg.get("video",{}).get("file_id")
    if video:
        t = msg.get("caption","").strip()
    run = DB.execute
    current=run("SELECT config FROM preferences WHERE id=1").fetchone()
    cfg=json.loads(current[0]) if current else controls.settings([],[])
    staff=user==OWNER or user in cfg['admins']
    if t=='/id': return str(user)
    if t=='/admin' and staff:
        return controls.panel(cfg,run("SELECT count(*) FROM items WHERE person=0").fetchone()[0],user==OWNER)
    if user==OWNER:
        try: new=controls.change(t,cfg)
        except ValueError as exc: return str(exc)
        if new is not None:
            try:
                for channel in new['channels']:
                    if channel not in cfg['channels'] and telegram.get_chat_member(chat_id=channel,user_id=int(TOKEN.split(':')[0]))['status'] not in ('creator','administrator'):
                        return 'Botni kanalga admin qiling.'
            except Exception: return 'Kanal yoki bot adminligini tekshiring.'
            run("INSERT OR REPLACE INTO preferences VALUES(1,?)",(json.dumps(new),))
            return 'Saqlandi. /admin'
    if not staff:
        try: missing=[c for c in cfg['channels'] if not controls.member(telegram.get_chat_member(chat_id=c,user_id=user))]
        except Exception: return 'Obuna tekshirilmadi. /tekshir'
        if missing: return controls.join_message(missing)
    if t=='/tekshir': t='/start'
    if t=='/reset':
        run('DELETE FROM sessions WHERE id=?',(user,))
        return 'Suhbat tozalandi. /start'
    mode,until=STEPS.pop(user,('',0))
    t,prompt,wait=controls.action(t,EXTRA_BUTTONS or RULES,mode if until>time.time() else '')
    if wait:
        STEPS[user]=(wait,time.time()+180)
        return prompt
    if t.startswith('/find '):
        matches=[k for k, in run('SELECT name FROM items WHERE person=0') if t[6:].strip().casefold() in k]
        if len(matches)==1 and not matches[0].startswith('/'): t=matches[0]
    if staff and t.startswith("/add "):
        key, sep, val = t[5:].partition("|")
        key = key.strip().casefold()
        if not key or len(key)>60 or key.startswith("/") or not (video or val.strip()):
            return "/add Nomi | Tavsif"
        run("INSERT OR REPLACE INTO items VALUES(0,?,?,?)",(key,val.strip()[:1800],video))
        return "Katalogga qo‘shildi."
    if staff and t.startswith("/del "):
        run("DELETE FROM items WHERE person=0 AND name=?",(t[5:].strip().casefold(),))
        return "Katalog yangilandi."
    if t.startswith("/save "):
        run("INSERT OR REPLACE INTO items VALUES(?,?,?,NULL)",(user,t[6:][:80],t[6:][:500]))
        return "Saqlandi."
    if t.startswith("/forget "):
        run("DELETE FROM items WHERE person=? AND name=?",(user,t[8:].strip()[:80]))
        return "Ro‘yxat yangilandi."
    if t=="/list":
        return "\n".join(r[0] for r in run("SELECT val FROM items WHERE person=? ORDER BY name LIMIT 50",(user,)))[:3800] or "Hozircha bo‘sh."
    if PROGRAM and t in ('/tasdiq','/bekor'):
        row=run("SELECT value FROM sessions WHERE id=?",(user,)).fetchone()
        state=json.loads(row[0]) if row else {}
        message,receipt=controls.confirm_request(state,t)
        if receipt:telegram.send_message(chat_id=OWNER,text=f"So‘rov · ID {user}\n"+receipt)
        run("INSERT OR REPLACE INTO sessions VALUES(?,?)",(user,json.dumps(state)))
        return message
    if t=="/katalog" or t.startswith("/find "):
        term=t[6:].casefold() if t.startswith("/find ") else ""
        matches="\n".join(r[0] for r in run("SELECT name FROM items WHERE person=0 ORDER BY name") if term in r[0])[:3800]
        if matches:return matches
        if '🎥 Film izlash' in EXTRA_BUTTONS:
            if not term:t='🎦 Filmlar'
        elif not term and EXTRA_BUTTONS and EXTRA_BUTTONS[0] in ('🛍 Mahsulotlar','🍽 Taomlar'):t=EXTRA_BUTTONS[0]
        else:return "Topilmadi."
    if t=="/xabar":
        return "Bot egasiga yuborish uchun /xabar matn yozing. Ismingiz o‘rniga Telegram ID ko‘rinadi."
    if t.startswith("/xabar "):
        telegram.send_message(chat_id=OWNER,text=f"Xabar · {user}\n"+t[7:][:1500])
        return "Bot egasiga yuborildi."
    if t=="/random":
        row=run("SELECT name FROM items WHERE person=0 ORDER BY random() LIMIT 1").fetchone()
        if not row and '🎥 Film izlash' in EXTRA_BUTTONS:row=('🍿 Bugungi film',)
        if not row:
            if '🎞 Film topish' in RULES:
                import secrets
                return secrets.choice([RULES[k] for k in RULES if RULES[k].startswith('Tavsiya —')] or [controls.empty_hint(RULES)])
            return controls.empty_hint(RULES)
        t=row[0]
    row=run("SELECT val, video FROM items WHERE person=0 AND name=?",(t.casefold(),)).fetchone()
    if row and row[1]:
        telegram.send_video(chat_id=user,video=row[1],caption=t[:60])
        return None
    if PROGRAM and not row:
        import runtime
        last=run("SELECT value FROM sessions WHERE id=?",(user,)).fetchone()
        try: answer,state=runtime.execute(PROGRAM,t,json.loads(last[0]) if last else {})
        except ValueError as e: return str(e)
        run("INSERT OR REPLACE INTO sessions VALUES(?,?)",(user,json.dumps(state)))
        return answer
    return RULES.get(t, row[0] if row else DEFAULT)

def main():
    if not TOKEN or not OWNER:
        raise SystemExit("BOT_TOKEN va OWNER_ID ni sozlang.")
    try:
        if telegram.get_webhook_info()["url"]:
            raise SystemExit("Webhook faol. Yangi token ishlating yoki eski hostingni uzing.")
        print("@"+User.from_dict(telegram.get_me()).username+" ishga tushdi.")
    except Exception:
        raise SystemExit("Token yoki internetni tekshiring.")
    start_db(os.getenv("DB_PATH","data.db"))
    while True:
        try:
            cursor=DB.execute("SELECT next_id FROM progress").fetchone()[0]
            for item in telegram.get_updates(offset=cursor,timeout=25,allowed_updates=["message"]):
                m=item.get("message",{})
                with DB:
                    DB.execute("UPDATE progress SET next_id=? WHERE id=1",(item["update_id"]+1,))
                    if m.get("chat",{}).get("type")!="private" or m["from"].get("is_bot"):
                        continue
                    try:
                        text=process(m)
                        if text:
                            telegram.send_message(chat_id=m["chat"]["id"],text=text,reply_markup=keyboard())
                    except Exception:
                        print("Xabarni qayta ishlashda xato.")
        except Exception:
            print("Aloqa uzildi. Qayta ulanish...")
            time.sleep(5)

if __name__=="__main__":
    main()
