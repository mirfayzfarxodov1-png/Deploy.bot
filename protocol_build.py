"""Build the portable wire schema from an installed aiogram 3.34.0 distribution.
No third party package is imported by a downloaded bot for this API client.
"""
import ast
import json
import sys
from pathlib import Path

def wire_type(node):
    if isinstance(node,ast.BinOp):
        return ' | '.join(sorted(set(wire_type(node.left).split(' | ')+wire_type(node.right).split(' | '))))
    if isinstance(node,ast.Subscript):
        if isinstance(node.value,ast.Name) and node.value.id=='list':
            return 'list['+wire_type(node.slice)+']'
        if isinstance(node.value,ast.Name) and node.value.id=='Literal':
            return 'str' if isinstance(node.slice,ast.Constant) and type(node.slice.value)==str else 'Any'
        return 'dict' if isinstance(node.value,ast.Name) and node.value.id=='dict' else 'Any'
    if isinstance(node,ast.Constant) and node.value is None:return 'None'
    if isinstance(node,ast.Name):
        if node.id in ('str','bool','float','int','dict','list'):return node.id
        if node.id=='ChatIdUnion':return 'int | str'
        if node.id=='DateTime':return 'int'
        if node.id.endswith('Union') or node.id in ('Default','Any','InputFile'):return 'Any'
        if node.id.isidentifier():return node.id
    return 'Any'

def fields(cls):
    for n in cls.body:
        if not isinstance(n,ast.AnnAssign) or not isinstance(n.target,ast.Name):continue
        name=n.target.id
        if name.startswith('_'):continue
        alias=name
        if isinstance(n.value,ast.Call):
            for kw in n.value.keywords:
                if kw.arg=='alias':alias=ast.literal_eval(kw.value)
        yield [name,alias,wire_type(n.annotation),int(n.value is None)]

def compile_schema(pkg):
    types={}
    methods={}
    for kind in ('types','methods'):
        for src in sorted((pkg/kind).glob('*.py')):
            if src.stem.startswith('_') or src.stem in ('base','input_file'):continue
            for cls in ast.parse(src.read_text(encoding='utf8')).body:
                if not isinstance(cls,ast.ClassDef):continue
                if kind=='types':
                    if cls.name[0].isupper():types[cls.name]=list(fields(cls))
                else:
                    for n in cls.body:
                        if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='__api_method__':
                            methods[ast.literal_eval(n.value)]=[src.stem,list(fields(cls))]
    return dict(types=types,methods=methods)

if __name__=='__main__':
    data=compile_schema(Path(sys.argv[1]))
    Path('protocol.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(len(data['types']),len(data['methods']))
