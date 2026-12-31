"""Python guest programs run only in a bounded Monty worker, never in CPython."""
import ast
import json
import re
import threading
from contextlib import contextmanager
from functools import lru_cache
from pydantic_monty import Monty

LIMITS = dict(max_feed_duration_secs=0.18, max_turn_duration_secs=0.24,
              max_memory=4_000_000, max_recursion_depth=56, max_total_sleep_secs=0.0)
LOCK = threading.Lock()
POOL = None

@contextmanager
def workers():
    global POOL
    with Monty(min_processes=1, max_processes=1, max_checkouts_per_worker=250,
               request_timeout=2.0, checkout_timeout=1.0) as pool:
        POOL=pool
        try:
            yield
        finally:
            POOL=None

TOKEN = re.compile(r'\d{5,16}:[\w-]{25,}|(?:gsk_|sk-)[A-Za-z0-9_-]{22,}',re.ASCII)
def inspect_source(src):
    if not isinstance(src,str) or len(src.encode())>65536 or len(src.splitlines())>410:
        raise ValueError('Fayl 64 KB yoki 410 qatordan katta.')
    if TOKEN.search(src):
        raise ValueError("Faylda maxfiy kalit bor. Uni olib tashlang va tokenni alohida kiriting.")
    try:
        root=ast.parse(src)
        nodes=list(ast.walk(root))
        if len(nodes)>4800: raise ValueError
        if any(isinstance(n,ast.Constant) and isinstance(n.value,str) and TOKEN.search(n.value) for n in nodes):
            raise ValueError('Tokenni koddan olib tashlang.')
    except (SyntaxError,RecursionError,OverflowError,MemoryError,ValueError) as e:
        msg=f'{e.lineno}-qatorda sintaksis xatosi.' if isinstance(e,SyntaxError) else 'Kod juda murakkab yoki maxfiy kalit bor.'
        raise ValueError(msg) from None
    return root

def _name(n):
    return n.attr if isinstance(n,ast.Attribute) else n.id if isinstance(n,ast.Name) else ''

class MessageAdapter(ast.NodeTransformer):
    """Convert basic text handlers into a single guest reply function."""
    def __init__(self,arg):
        self.arg=arg
    def visit_Attribute(self,node):
        if isinstance(node.value,ast.Name) and node.value.id==self.arg and node.attr=='text':
            return ast.Name('text',ast.Load())
        return self.generic_visit(node)
    def visit_Await(self,node):
        return self.visit(node.value)
    def visit_Expr(self,node):
        call=node.value
        if isinstance(call,ast.Await): call=call.value
        if isinstance(call,ast.Call) and _name(call.func) in ('send_message','reply_to','reply','answer','reply_text'):
            value=next((k.value for k in call.keywords if k.arg=='text'),None)
            if value is None and call.args: value=call.args[-1]
            if value is not None: return ast.Return(self.visit(value))
        return self.generic_visit(node)

def adapt(root):
    branches=[]
    for node in root.body:
        if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) or not node.args.args: continue
        for dec in node.decorator_list:
            if not isinstance(dec,ast.Call) or _name(dec.func) not in ('message_handler','message'): continue
            commands=[];catch=False
            for arg in dec.args:
                if isinstance(arg,ast.Call) and _name(arg.func)=='CommandStart': commands.append('start')
                elif isinstance(arg,ast.Call) and _name(arg.func)=='Command':
                    commands.extend(c.value for c in arg.args if isinstance(c,ast.Constant) and isinstance(c.value,str))
                else: raise ValueError('Bu aiogram filtri mos emas. reply(text, state) yozing.')
            for kw in dec.keywords:
                if kw.arg=='commands' and isinstance(kw.value,(ast.List,ast.Tuple)):
                    commands.extend(c.value for c in kw.value.elts if isinstance(c,ast.Constant) and isinstance(c.value,str))
                elif kw.arg=='func' and isinstance(kw.value,ast.Lambda) and isinstance(kw.value.body,ast.Constant) and kw.value.body.value is True:
                    catch=True
                elif kw.arg=='content_types' and ast.unparse(kw.value)=="['text']": catch=True
                else: raise ValueError('Faqat matn va oddiy commands filtrlari mos.')
            if not commands and not catch and (dec.args or dec.keywords): raise ValueError('Buyruqni o‘qib bo‘lmadi.')
            converter=MessageAdapter(node.args.args[0].arg)
            body=[converter.visit(n) for n in node.body]
            if not any(isinstance(n,ast.Return) for part in body for n in ast.walk(part)):
                raise ValueError('Javob topilmadi. reply(text, state) orqali matn qaytaring.')
            if commands:
                condition=ast.Compare(ast.Name('text',ast.Load()),[ast.In()],[ast.List([ast.Constant('/'+s.lstrip('/')) for s in commands],ast.Load())])
                branches.append(ast.If(condition,body,[]))
            else:
                branches.extend(body)
    if not branches:
        raise ValueError('reply(text) yoki reply(text, state) kerak. Oddiy TeleBot va aiogram matn handlerlari ham qabul qilinadi.')
    fn=ast.parse('def reply(text,state): pass').body[0]
    fn.body=branches+[ast.Return(ast.Constant('Buyruqlar uchun /start ni bosing.'))]
    return ast.Module(body=[fn],type_ignores=[])

@lru_cache(maxsize=64)
def prepare(src):
    root=inspect_source(src)
    funcs=[n for n in root.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=='reply']
    adapted=not funcs
    try:
        if adapted:
            root=adapt(root)
            funcs=root.body
        f=funcs[0]
        if len(funcs)!=1 or not isinstance(f,ast.FunctionDef) or len(f.args.args) not in (1,2) or f.decorator_list or f.args.vararg or f.args.kwonlyargs or f.args.posonlyargs or f.args.kwarg:
            raise ValueError('Bitta def reply(text) yoki def reply(text, state) kerak.')
        for n in ast.walk(root):
            if isinstance(n,(ast.Import,ast.ImportFrom,ast.AsyncFunctionDef,ast.ClassDef,ast.Await,ast.Yield)):
                raise ValueError('Tashqi kutubxonalar va polling qo‘llanmaydi. reply(text, state) ishlating.')
            if isinstance(n,ast.Attribute) and n.attr.startswith('_') or isinstance(n,ast.Name) and n.id.startswith('__'):
                raise ValueError('Ichki atributlardan foydalanib bo‘lmaydi.')
            if isinstance(n,ast.Call) and _name(n.func) in ('exec','eval','compile','input','open','print','exit','getattr','setattr','globals','locals'):
                raise ValueError('Fayl, terminal va tashqi tizimga kirish yopiq.')
        buttons=[]
        for n in root.body:
            if isinstance(n,ast.Assign) and len(n.targets)==1 and _name(n.targets[0])=='BUTTONS':
                labels=ast.literal_eval(n.value)
                if not isinstance(labels,list) or len(labels)>20 or any(type(k)!=str or not 1<=len(k.strip())<=64 for k in labels):
                    raise ValueError('BUTTONS — 20 tagacha matnli tugma ro‘yxati.')
                buttons=labels
        code=ast.unparse(ast.fix_missing_locations(root))
        if len(code.encode())>65536: raise ValueError('Kod juda katta.')
    except (RecursionError,AttributeError,IndexError,TypeError,KeyError,MemoryError):
        raise ValueError('Faylni o‘qib bo‘lmadi. Oddiy Python funksiyasini yuklang.') from None
    return code,len(f.args.args),buttons,adapted

def execute(src,text,state):
    code,arity,_,_=prepare(src)
    suffix='\n_bm_result = reply(_bm_text'+(', _bm_state' if arity==2 else '')+')\n'
    # Keep all guest values in the VM except a bounded JSON string.
    suffix+='import json as _bm_json\n_bm_json.dumps([_bm_result, _bm_state])[:32001]'
    def feed(pool):
        with pool.checkout(limits=LIMITS) as sess:
            return sess.feed_run(code+suffix,inputs={'_bm_text':text[:4096],'_bm_state':state},print_callback=lambda *args: None)
    try:
        if not LOCK.acquire(timeout=.5): raise ValueError('Server band.')
        try:
            if POOL is not None: result=feed(POOL)
            else:
                with Monty(max_processes=1,request_timeout=2.0) as pool: result=feed(pool)
        finally:
            LOCK.release()
        if type(result)!=str or len(result)>32000: raise TypeError
        msg,saved=json.loads(result)
        if type(saved)!=dict or len(json.dumps(saved).encode())>8192 or type(msg)!=str or not msg.strip() or len(msg)>3900 or '\0' in msg:
            raise TypeError
        return msg,saved
    except (TypeError,ValueError,RecursionError):
        raise ValueError('reply 1–3900 belgili matn qaytarsin. Holat 8 KB dan oshmasin.') from None
    except Exception as exc:
        reason=type(exc).__name__
        raise ValueError(f'Python sinovi o‘tmadi ({reason}). /start javobi, ishlatilgan funksiyalar va vaqt limitini tekshiring.') from None
