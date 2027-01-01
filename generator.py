"""Safe export: only JSON-compatible strings cross into the standalone program."""
import io
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

RUNNER = Path("standalone.py").read_text(encoding="utf8")
HELP = """BotMakon — mustaqil Telegram bot

1. Python 3.10 yoki yangiroq versiyani o‘rnating. Qo‘shimcha paket kerak emas.
2. @BotFather orqali alohida bot yarating. Tokenni chat yoki GitHub’ga yubormang.
3. BotMakon bosh botida /id orqali o‘z Telegram raqamingizni oling.
4. Windows uchun start.cmd ni bosing. Yoki server muhitida BOT_TOKEN va OWNER_ID
   ni belgilang va python bot.py buyrug‘ini ishga tushiring.
5. Botni ochib /start bosing. Bot egasi sifatida /add Nomi | Tavsif jo‘nating.
   Video yuborish uchun izohiga /add Nomi yozing. /del Nomi bilan o‘chiring.
   /xabar matn foydalanuvchining Telegram ID si va xabarini egaga yo‘llaydi.
   /katalog, /find so‘z, /random, /save matn, /list, /forget matn ishlaydi.
6. Bot ishlashi uchun jarayon ochiq tursin. data.db ni doimiy diskda saqlang.
   Yangilash uchun botni to‘xtating, data.db ni nusxalang va bot.py ni almashtiring.
   Saytdagi mavjud yozuvlar mustaqil dasturga avtomatik o‘tmaydi.
7. reply.py BotMakon serveriga yuklanadigan qoidalar fayli. Uni tahrirlasangiz,
   BotMakon orqali yangi ZIP yarating. bot.py yakka holda ham ishlaydi.
"""
START = """@echo off
cd /d "%~dp0"
setlocal
set /p OWNER_ID=Telegram ID:
powershell -NoProfile -Command "$s=Read-Host 'BOT_TOKEN' -AsSecureString; $env:BOT_TOKEN=[System.Net.NetworkCredential]::new('', $s).Password; py -3 bot.py"
pause
"""

def bundle(rules, src, program=False, buttons=None):
    rules = rules.copy()
    fallback = rules.pop(None)
    # The compact source preview omits the shared SDK. portable_zip adds it at export.
    # Split before inserting user data so a replacement cannot affect its contents.
    prefix, tail = RUNNER.split("RULES = {}  # generated",1)
    tail = tail.replace('DEFAULT = "Menyudan tanlang."', "DEFAULT = "+repr(fallback),1)
    code = prefix+"RULES = {\n"+"".join(f"    {k!r}: {v!r},\n" for k,v in rules.items())+"}"+tail
    if program:
        code=code.replace('PROGRAM = None\nEXTRA_BUTTONS = []', 'PROGRAM = '+repr(src)+'\nEXTRA_BUTTONS = '+repr(buttons or []),1)
    compile(code,"bot.py","exec")
    stream=io.BytesIO()
    with ZipFile(stream,"w",ZIP_DEFLATED) as z:
        z.writestr("bot.py",code)
        z.writestr("reply.py",src)
        z.write('controls.py','controls.py')
        guide=HELP.replace("Python 3.10 yoki yangiroq versiyani o‘rnating. Qo‘shimcha paket kerak emas.","Python 3.12 o‘rnating. ZIP ichidagi fayllarni bir papkada saqlang.").replace("bot.py yakka holda ham ishlaydi.","/admin orqali botni boshqaring.")
        if program:
            z.write('runtime.py','runtime.py')
            z.writestr('requirements.txt','pydantic-monty==1.7.0\n')
            guide="Avval python -m pip install -r requirements.txt ni bajaring.\n"+guide
        z.writestr("README.txt",guide+"\nBot egasi /kanal @kanal va /admin_add ID yordamida sozlaydi.")
        z.writestr("start.cmd",START.replace("\n","\r\n"))
    return stream.getvalue()

def project_files(src,full,archive):
    if not full:
        with ZipFile(io.BytesIO(archive(src))) as z:
            return {n:z.read(n).decode() for n in dict.fromkeys(['reply.py']+z.namelist())}
    import ast
    try: ast.parse(src)
    except SyntaxError as e: raise ValueError(f'{e.lineno}-qatorda Python sintaksisi noto‘g‘ri.') from None
    return {'bot.py':src,'requirements.txt':'pyTelegramBotAPI>=4.20,<5\n',
            '.env.example':'BOT_TOKEN=\nOWNER_ID=\n',
            'README.md':'# Telegram bot\n\nKodni ko‘rib chiqing. Python 3.12 muhitida python -m pip install -r requirements.txt ni bajaring. .env.example dagi BOT_TOKEN va OWNER_ID qiymatlarini muhit o‘zgaruvchilari sifatida o‘rnating. python bot.py bilan ishga tushiring. Tokenni kodga yozmang.\n',
            '.gitignore':'.env\n*.db\n*.sqlite*\n__pycache__/\n'}

def pack(files):
    stream=io.BytesIO()
    with ZipFile(stream,'w',ZIP_DEFLATED) as z:
        for path,content in files.items(): z.writestr(path,content)
    return stream.getvalue()
