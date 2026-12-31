"""BotMakon • Python 3.10+ • SQLite • faqat standart kutubxona.
BOT_TOKEN va OWNER_ID muhit o‘zgaruvchilarini o‘rnating.
BotMakon webhooki ulangan bo‘lsa, boshqa bot tokenini tanlang.
"""
import json
import os
import sqlite3
import time
import urllib.request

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

def start_db(path):
    global DB
    DB = sqlite3.connect(path)
    DB.executescript("""
        CREATE TABLE IF NOT EXISTS items(
        person INTEGER, name TEXT, val TEXT, video TEXT, PRIMARY KEY(person,name));
        CREATE TABLE IF NOT EXISTS progress(id INTEGER PRIMARY KEY, next_id INTEGER);
        INSERT OR IGNORE INTO progress VALUES(1,0);
    """)

def keyboard():
    labels = [k for k in RULES if k not in ("/start", "/yordam") and len(k)<=64][:20]
    labels += ["/katalog", "/random", "/list", "/yordam"]
    return {"keyboard":[labels[i:i+2] for i in range(0,len(labels),2)],"resize_keyboard":True}

def process(msg):
    user = msg["from"]["id"]
    t = msg.get("text","").strip()
    video = msg.get("video",{}).get("file_id")
    if video:
        t = msg.get("caption","").strip()
    run = DB.execute
    if user==OWNER and t.startswith("/add "):
        key, sep, val = t[5:].partition("|")
        key = key.strip().casefold()
        if not key or len(key)>60 or key.startswith("/") or not (video or val.strip()):
            return "/add Nomi | Tavsif"
        run("INSERT OR REPLACE INTO items VALUES(0,?,?,?)",(key,val.strip()[:1800],video))
        return "Katalogga qo‘shildi."
    if user==OWNER and t.startswith("/del "):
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
    if t=="/katalog" or t.startswith("/find "):
        term=t[6:].casefold() if t.startswith("/find ") else ""
        return "\n".join(r[0] for r in run("SELECT name FROM items WHERE person=0 ORDER BY name") if term in r[0])[:3800] or "Topilmadi."
    if t=="/xabar":
        return "Bot egasiga yuborish uchun /xabar matn yozing. Ismingiz o‘rniga Telegram ID ko‘rinadi."
    if t.startswith("/xabar "):
        call("sendMessage",chat_id=OWNER,text=f"Xabar · {user}\n"+t[7:][:1500])
        return "Bot egasiga yuborildi."
    if t=="/random":
        row=run("SELECT name FROM items WHERE person=0 ORDER BY random() LIMIT 1").fetchone()
        if not row:
            return "Katalog hozircha bo‘sh."
        t=row[0]
    row=run("SELECT val, video FROM items WHERE person=0 AND name=?",(t.casefold(),)).fetchone()
    if row and row[1]:
        call("sendVideo",chat_id=user,video=row[1],caption=t[:60])
        return None
    return RULES.get(t, row[0] if row else DEFAULT)

def main():
    if not TOKEN or not OWNER:
        raise SystemExit("BOT_TOKEN va OWNER_ID ni sozlang.")
    try:
        if call("getWebhookInfo")["url"]:
            raise SystemExit("Webhook faol. Yangi token ishlating yoki eski hostingni uzing.")
        print("@"+call("getMe")["username"]+" ishga tushdi.")
    except Exception:
        raise SystemExit("Token yoki internetni tekshiring.")
    start_db(os.getenv("DB_PATH","data.db"))
    while True:
        try:
            cursor=DB.execute("SELECT next_id FROM progress").fetchone()[0]
            for item in call("getUpdates",offset=cursor,timeout=25,allowed_updates=["message"]):
                m=item.get("message",{})
                with DB:
                    DB.execute("UPDATE progress SET next_id=? WHERE id=1",(item["update_id"]+1,))
                    if m.get("chat",{}).get("type")!="private" or m["from"].get("is_bot"):
                        continue
                    try:
                        text=process(m)
                        if text:
                            call("sendMessage",chat_id=m["chat"]["id"],text=text,reply_markup=keyboard())
                    except Exception:
                        print("Xabarni qayta ishlashda xato.")
        except Exception:
            print("Aloqa uzildi. Qayta ulanish...")
            time.sleep(5)

if __name__=="__main__":
    main()
