"""Generate dependency-free Python wire models and named Telegram methods."""
from functools import lru_cache
from pathlib import Path
import ast
import json
import re

COMMON='''from __future__ import annotations
from dataclasses import dataclass
from typing import Any

def wire(value):
    if isinstance(value, Model):
        return value.as_dict()
    if isinstance(value, (list,tuple)):
        return [wire(v) for v in value]
    if isinstance(value,dict):
        return {k:wire(v) for k,v in value.items() if v is not None}
    return value

class Model:
    """JSON representation of a Telegram object. Nested mappings may be passed directly."""
    def as_dict(self):
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data,dict):
            raise TypeError('Expected a JSON object')
        return cls(**{name:data[alias] for name,alias in cls._keys.items() if alias in data})

    def validate(self):
        for key in self._required:
            if getattr(self,key) is None:
                raise ValueError(type(self).__name__+'.'+key+' is required')
        return self
'''

CLIENT='''from __future__ import annotations
from typing import Any
from .models import *

class Telegram:
    """Typed JSON calls. The transport is responsible for authentication and timeouts."""
    def __init__(self, transport):
        self._transport = transport

    def request(self, method, **data):
        return self._transport(method, **wire(data))
'''

def annotation(kind,names):
    return re.sub(r'\b[A-Za-z_]\w*\b',lambda m:m[0] if m[0] in names else 'Any',kind)

@lru_cache(maxsize=1)
def sdk_files():
    schema=json.loads(Path('protocol.json').read_text())
    names=set(schema['types'])|{'float','str','bool','int','Any','None','dict','list'}
    models=[COMMON]
    methods=[CLIENT]
    for cls,fields in schema['types'].items():
        keys={k:a for k,a,t,needed in fields}
        required=tuple(k for k,a,t,needed in fields if needed)
        models+=['','@dataclass(kw_only=True)',f'class {cls}(Model):',f'    _keys = {keys!r}',f'    _required = {required!r}']
        for k,a,t,needed in fields:
            kind=annotation(t,names)
            if not needed and 'None' not in kind:kind+=' | None'
            models.append('    '+k+': '+kind+('' if needed else ' = None'))
        models+=['','    def as_dict(self):','        self.validate()','        data = {}']
        for k,a,t,needed in fields:
            if needed:models.append(f'        data[{a!r}] = wire(self.{k})')
            else:
                models+=[f'        if self.{k} is not None:',f'            data[{a!r}] = wire(self.{k})']
        models.append('        return data')
    for api,(method,fields) in schema['methods'].items():
        methods+=['',f'    def {method}(self,'+(' *,' if fields else '')]
        for k,a,t,needed in fields:
            kind=annotation(t,names)
            if not needed and 'None' not in kind:kind+=' | None'
            methods.append(f'            {k}: '+kind+('' if needed else ' = None')+',')
        methods+=['            **extra):','        _body = dict(extra)']
        for k,a,t,needed in fields:
            if needed:
                methods+=[f'        if {k} is None:',f'            raise ValueError("{api} requires {a}")',f'        _body[{a!r}] = wire({k})']
            else:
                methods+=[f'        if {k} is not None:',f'            _body[{a!r}] = wire({k})']
        methods.append(f'        return self.request({api!r}, **_body)')
    files={'telegram_api/__init__.py':'from .client import Telegram\n',
           'telegram_api/models.py':'\n'.join(models)+'\n',
           'telegram_api/client.py':'\n'.join(methods)+'\n',
           'telegram_api/LICENSE.txt':'Schema adapted from aiogram 3.34.0.\n'+Path('aiogram-LICENSE.txt').read_text()}
    for name,src in files.items():
        if name.endswith('.py'):compile(src,name,'exec')
    return files

def source_lines(files):
    return sum(1 for k,src in files.items() if k.endswith('.py') for line in src.splitlines()
               if line.strip() and not line.lstrip().startswith('#'))

def include_sdk(files):
    extra=sdk_files()
    all_files={**files,**extra}
    all_files['README.txt']+='''

Telegram uchun Python modullari
telegram_api/client.py — nomlangan JSON so‘rovlari. Fayl yuklashda file_id yoki URL ishlating.
telegram_api/models.py — Telegram obyektlarini o‘qish va JSON shakliga o‘tkazish.
Shablon mantig‘i reply.py ichida. ZIP ichidagi papkalarni birga saqlang.
''' + f"Umumiy API modullari · {source_lines(extra)} qator. Shablon qoidalari · {source_lines({'reply.py':files['reply.py']})} qator.\n"
    return all_files
