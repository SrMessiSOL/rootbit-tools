"""Local, declaration-only, content-pinned packages. No build scripts or network."""
import hashlib
import json
import re
import tempfile
from pathlib import Path
from .language import check,ident
from .codec import MAX_SOURCE

MANIFEST='Rootbit.json'
LOCK='Rootbit.lock'

def read(path):
    check(path.is_file() and path.stat().st_size<=MAX_SOURCE,f'invalid or oversized file {path}')
    return path.read_bytes()

def create(folder):
    name = ident(folder.name.replace('-', '_'))
    folder.mkdir()
    (folder/'src').mkdir()
    (folder/MANIFEST).write_text(json.dumps(dict(name=name,version='0.1.0'),indent=2)+'\n')
    (folder/LOCK).write_text('{}\n')
    (folder/'src/main.root').write_text(f"""program {name}
input amount:u64
account state signer mut owned value:u64
require amount <= 1000000
prove amount * 2 <= 2000000
state.value = amount * 2
accept
""")
    (folder/'tests').mkdir()
    case = dict(inputs={'amount':21},accounts={'state':{'value':41}}, expect={'state.value':42})
    (folder/'tests/cases.json').write_text(json.dumps([case],indent=2)+'\n')
    (folder/'.gitignore').write_text('/build/\n')

def check_lock(base, *, source=None):
    """Check every lock entry, including dependencies not imported by main."""
    if source is not None:
        check(source.resolve().parent == base.resolve() / 'src',
              '--locked expects a source file in this project’s src directory')
    entries = lock(base)
    for name,digest in entries.items():
        data = read(local(base,'vendor/'+digest+'.root'))
        check(validate(data)==digest,'package integrity failure: '+name)
    return entries

def local(base,rel):
    p=base/rel
    check(p.resolve().is_relative_to(base.resolve()),'path outside project')
    return p

def unique_entries(pairs):
    result = {}
    for name, value in pairs:
        check(name not in result, 'duplicate entry: ' + name)
        result[name] = value
    return result


def lock(base):
    meta=json.loads(read(local(base,MANIFEST)))
    check(isinstance(meta,dict) and isinstance(meta.get('name'),str),'invalid project')
    return parse_lock(read(local(base,LOCK)))


def parse_lock(data):
    deps=json.loads(data, object_pairs_hook=unique_entries)
    check(isinstance(deps,dict) and len(deps)<=64,'invalid lock')
    for k,v in deps.items():
        ident(k)
        check(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v),'invalid dependency hash')
    return deps

def validate(data):
    from .frontend import lower_errors
    from .features import functions
    for line in functions(lower_errors(data.decode())).splitlines():
        s=line.strip()
        check(not s or s.startswith(('#','fn ','struct ','enum ','checked enum ','type ')),'libraries may contain declarations only')
    return hashlib.sha256(data).hexdigest()

def change(base,source=None,remove=None):
    deps=lock(base)
    if source:
        key=ident(source.stem)
        check(key in deps or len(deps)<64,'too many packages')
        data=read(source)
        digest=validate(data)
        path=local(base,'vendor/'+digest+'.root')
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            with path.open('xb') as f:f.write(data)
        check(read(path)==data,'vendor hash mismatch')
        deps[key]=digest
    else:
        check(remove in deps,'unknown package')
        del deps[remove]
    target = local(base, LOCK)
    encoded = (json.dumps(deps, sort_keys=True, indent=2) + '\n').encode()
    if target.read_bytes() == encoded:
        return
    # A same-directory replacement preserves the previous lock on write failure.
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        staged = Path(tmp) / LOCK
        staged.write_bytes(encoded)
        staged.replace(target)

def source(path, *, text=None, origins=None):
    if text is None: text=read(path).decode()
    if origins is not None:
        origins[:] = range(1, len(text.splitlines())+1)
    if not re.search(r'(?m)^\s*use\s+',text):return text
    base=path.resolve().parent.parent
    return expand_modules(text, lock(base), lambda h: read(local(base,'vendor/'+h+'.root')), origins)


def expand_modules(text, deps, load, origins=None):
    output=[]
    namespaces={}
    old_names = set()
    total=len(text)
    mapped=[]
    for number,line in enumerate(text.splitlines(),1):
        m=re.fullmatch(r'\s*use\s+(\w+)(?:\s+as\s+(\w+))?\s*',line)
        if m:
            name=m[1]
            check(name in deps,'missing package '+name)
            data=load(deps[name])
            check(validate(data)==deps[name],'package integrity failure')
            total+=len(data)
            check(total<=MAX_SOURCE,'project too large')
            line=data.decode()
            if m[2]:
                alias=ident(m[2])
                check(alias not in namespaces,'duplicate namespace '+alias)
                exports=set(re.findall(r'(?m)^\s*(?:fn|type|error|struct|(?:checked\s+)?enum)\s+(\w+)',line))
                prefix=alias+'__'
                check(prefix not in text,'reserved module prefix '+prefix)
                new_names = {prefix + export for export in exports}
                check(old_names.isdisjoint(new_names), 'module name collision')
                old_names.update(new_names)
                namespaces[alias]=exports
                def scope(token):
                    value=token[0]
                    if line[token.end():].lstrip().startswith(':'):
                        return value
                    return prefix+value if value in exports else value
                line=re.sub(r'"(?:[^"\\]|\\.)*"|#[^\n]*|\b\w+\b',scope,line)
        elif '::' in line:
            def resolve(token):
                if token[1] is None:return token[0]
                alias,member=token.groups()
                check(member in namespaces.get(alias,()),'unknown module member '+token[0])
                return alias+'__'+member
            line=re.sub(r'"(?:[^"\\]|\\.)*"|#.*|\b(\w+)::(\w+)\b',resolve,line)
        if origins is not None:
            mapped.extend([None]*(line.count('\n')+1) if m else [number])
        output.append(line)
    if origins is not None:
        origins[:] = mapped
    return '\n'.join(output)
