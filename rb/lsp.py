"""Rootbit stdio language server. No filesystem reads for editor buffers."""
import json
import re
import sys
from .compiler import Compiler
from .ir import encode
from .language import Program, META, TOKEN_FIELDS

KEYWORDS = 'solana match case type fn muldiv muldiv_up muldiv_strict pow_scaled program error checked enum struct use as return input account callee pda require prove invariant ensures let var if else end invoke accept signer mut owned token token2022 mint2022 clockvar transfer_checked transfer_fee_checked'.split()

def completions(text, prefix):
    from .solana import FORMS, expand
    if re.search(r'\bsolana\.\w*$',prefix):return sorted(FORMS)
    if 'solana.' in text:
        try:text=expand(text)
        except ValueError:pass
    match = re.search(r'(\w+(?:\.\w+)*)\.\w*$', prefix)
    if match:
        parts = match[1].split('.')
        root = parts.pop(0)
        types, fields, members = {}, set(), {}
        for row in text.splitlines():
            words = row.split('#')[0].split()
            if words[:1]==['checked']:words=words[1:]
            if words[:2]==['enum',root]:return sorted(words[2:])
            if len(words)<2:continue
            if words[0]=='struct':
                name,_,param=words[1].rstrip('>').partition('<')
                types[name]=(param,words[2:])
            if words[:2]==['account',root]:
                fields.update(META)
                if {'token','token2022'} & set(words):fields.update(TOKEN_FIELDS)
                if 'clockvar' in words:fields.update(['slot','epoch','unix_timestamp'])
                if 'mint2022' in words:fields.update(['supply','decimals'])
                members=dict(w.split(':',1) for w in words[2:] if ':' in w)
            if words[0]=='input':
                for w in words[1:]:
                    if w.startswith(root+':'):members['']=w.split(':',1)[1]
        for key in ['']+parts:
            if key:fields.clear()
            if key not in members:
                if key:return []
                continue
            name,_,arg=members[key].rstrip('>').partition('<')
            param,items=types.get(name,('',[]))
            members={}
            for item in items:
                field,_,kind=item.partition(':')
                members[field]=arg if kind==param else kind
        return sorted(fields | set(members))
    return sorted(set(KEYWORDS + re.findall(r'^\s*(?:account|callee|let|var|fn|error|struct|enum|checked enum|type)\s+(\w+)',text,re.M)
                      +re.findall(r'\b(\w+)\s*:',text)))


def symbols(text):
    """Index top-level declarations and account fields in the current buffer."""
    for line,row in enumerate(text.split('\n')):
        code=_source(row)
        decl=re.match(r'\s*(?:(?:checked )?(?:account|callee|let|var|fn|enum|struct|error|type|program)\s+|solana\.(?:custody_state|token_program|token2022_program)\(\s*)(\w+)',code)
        base=''
        if decl:
            yield decl[1],line,decl.start(1),decl.end(1)
            if code.lstrip().startswith(('account ','struct ')):base=decl[1]+'.'
        if base or code.lstrip().startswith('input '):
            for field in re.finditer(r'\b(\w+)\s*:',code):
                yield base+field[1],line,field.start(1),field.end(1)


def _source(row):
    # Mask literals without moving subsequent columns, including in incomplete edits.
    return re.sub(r'"(?:\\.|[^"\\])*"?|#.*', lambda m: ' ' * len(m[0]), row)


def _location(uri, line, row, start, end):
    def point(index):
        return dict(line=line, character=len(row[:index].encode('utf-16-le')) // 2)
    return dict(uri=uri, range=dict(start=point(start), end=point(end)))


def locations(text, uri):
    rows = text.split('\n')
    for name, line, start, end in symbols(text):
        yield name, _location(uri, line, rows[line], start, end)


def _occurrences(text, uri):
    declarations = {}
    by_span = {}
    for name, line, start, end in symbols(text):
        declarations.setdefault(name, []).append((line, start, end))
        by_span[line, start, end] = name
    for line, row in enumerate(text.split('\n')):
        code = _source(row)
        for token in re.finditer(r'\b\w+(?:\.\w+)*', code):
            name = ''
            for part in re.finditer(r'\w+', token[0]):
                start = token.start() + part.start()
                end = token.start() + part.end()
                span = line, start, end
                name = by_span.get(span, name + '.' + part[0] if name else part[0])
                if len(declarations.get(name, ())) == 1:
                    yield name, _location(uri, line, row, start, end), span in by_span


def _target(items, pos):
    for name, loc, _ in items:
        bounds = loc['range']
        if (bounds['start']['line'] == pos['line'] and
                bounds['start']['character'] <= pos['character'] <= bounds['end']['character']):
            return name


def definition(text, uri, pos):
    items = list(_occurrences(text, uri))
    name = _target(items, pos)
    return [loc for key, loc, decl in items if decl and key == name]


def references(text, uri, pos, include_declaration):
    items = list(_occurrences(text, uri))
    name = _target(items, pos)
    return [loc for key, loc, decl in items if key == name and (include_declaration or not decl)]


def diagnostics(text, origins=None):
    try:
        if len(text)>65536: raise ValueError('editor source limit exceeded')
        if origins is None:
            origins = list(range(1,len(text.splitlines())+1))
        Compiler(Program(encode(text,origins=origins))).build()
        return []
    except Exception as exc:
        m=re.search(r'line (\d+)',str(exc))
        line=max(0,min(text.count('\n'),int(m[1])-1 if m else 0))
        if m and origins and line < len(origins):
            line = (origins[line] or 1)-1
        point=dict(line=line,character=0)
        from difflib import get_close_matches
        message=str(exc)
        for n,row in enumerate(text.splitlines()):
            word=row.strip().split(' ',1)[0]
            if word.isidentifier() and word not in KEYWORDS and '=' not in row:
                close=get_close_matches(word,KEYWORDS,n=1,cutoff=.82)
                if close:
                    point['line']=n
                    message+=' — Did you mean '+close[0]+'?'
                    break
        return [dict(range=dict(start=point,end=point),severity=1,source='rootbit',message=message)]

def format_edits(text):
    from .style import formatted
    new = formatted(text)
    if new == text or formatted(new) != new:
        return []
    try:
        if encode(text) != encode(new):
            return []
    except Exception:
        return []
    rows = text.split('\n')
    end = dict(line=len(rows)-1, character=len(rows[-1].encode('utf-16-le'))//2)
    return [dict(range=dict(start=dict(line=0, character=0), end=end), newText=new)]


def rename(text, uri, pos, new):
    from .language import ident
    if not isinstance(new,str):
        return None
    try:
        ident(new)
    except (ValueError, AttributeError):
        return None
    if (not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', new) or new in KEYWORDS
            or re.search(r'\b'+re.escape(new)+r'\b', text)
            or re.search(r'(?m)^\s*(fn|use|struct|enum|match)\b', text)):
        return None
    items = list(_occurrences(text, uri))
    key = _target(items, pos)
    if not key or key in KEYWORDS or key in META or key in TOKEN_FIELDS or diagnostics(text):
        return None
    rows = text.split('\n')
    edits = []
    for name, loc, decl in reversed(items):
        if name != key:
            continue
        span = loc['range']
        i = span['start']['line']
        if decl and not re.match(r'\s*(account|input|let|var)\s', rows[i]):
            return None
        line = rows[i].encode('utf-16-le')
        start, end = (span[k]['character']*2 for k in ('start','end'))
        rows[i] = (line[:start]+new.encode('utf-16-le')+line[end:]).decode('utf-16-le')
        edits.append(dict(range=span, newText=new))
    if diagnostics('\n'.join(rows)):
        return None
    return dict(changes={uri:edits})


def workspace(uri, docs):
    from . import project, registry
    base = uri.rsplit('/src/',1)[0]
    lock = base+'/Rootbit.lock'
    if lock in docs:
        pins = project.parse_lock(docs[lock])
    else:
        pins = {k.split('@')[0]:v for k,v in registry.index('builtin').items()}

    def load(digest):
        path = base+'/vendor/'+digest+'.root'
        if path not in docs:
            raise ValueError('Open Rootbit.lock and vendor/'+digest+'.root to check this import')
        return docs[path].encode()
    return base, pins, load


def project_issues(uri, docs):
    from . import project
    text = docs[uri]
    try:
        if uri.endswith('/Rootbit.lock'):
            project.parse_lock(text)
            return []
        if '/vendor/' in uri:
            if not uri.endswith('/'+project.validate(text.encode())+'.root'):
                raise ValueError('Package content differs from its filename digest')
            return []
        if '/src/' not in uri or not re.search(r'(?m)^\s*use\s+', text):
            return diagnostics(text)
        _, pins, load = workspace(uri, docs)
        origins = []
        expanded = project.expand_modules(text, pins, load, origins)
        return diagnostics(expanded,origins)
    except (ValueError, TypeError, RecursionError, AttributeError) as exc:
        point = dict(line=0,character=0)
        return [dict(range=dict(start=point,end=point),severity=1,source='rootbit',message=str(exc))]


def imports(text, uri, docs):
    from .project import validate
    if not uri.startswith('file:') or '/src/' not in uri:
        return
    try:
        base, pins, load = workspace(uri, docs)
    except (ValueError, TypeError, RecursionError, AttributeError):
        return
    for match in re.finditer(r'(?m)^[ \t]*use[ \t]+(\w+)(?:[ \t]+as[ \t]+(\w+))?[ \t]*\r?$', text):
        digest = pins.get(match[1])
        if not digest:
            continue
        try:
            body = load(digest)
            if validate(body) != digest:
                continue
        except (ValueError, RecursionError):
            continue
        path = base+'/vendor/'+digest+'.root'
        for name, loc in locations(body.decode(), path):
            yield (match[2]+'::' if match[2] else '')+name, loc


def project_refs(uri, pos, docs, include=False):
    text = docs.get(uri,'')
    found = jump(text,uri,pos,docs)
    if len(found)!=1 or '/vendor/' not in found[0]['uri']:
        return references(text,uri,pos,include)
    target = found[0]
    hits = [target] if include else []
    for path, data in docs.items():
        if '/src/' not in path:
            continue
        for name, loc in imports(data,path,docs):
            if loc != target:
                continue
            pattern = re.compile(r'(?<![\w.:])'+re.escape(name)+r'\b')
            for i,row in enumerate(data.split('\n')):
                code = _source(row)
                if code.lstrip().startswith('use '):
                    continue
                for token in pattern.finditer(code):
                    hits.append(_location(path,i,row,*token.span()))
    return hits


def jump(text, uri, pos, docs):
    local = definition(text, uri, pos)
    rows = text.split('\n')
    if not 0 <= pos['line'] < len(rows):
        return []
    row = rows[pos['line']]
    for token in re.finditer(r'\b\w+(?:::\w+)?', _source(row)):
        span = _location(uri, pos['line'], row, *token.span())['range']
        if span['start']['character'] <= pos['character'] <= span['end']['character']:
            if local and '::' not in token[0]:
                return local
            return [loc for key, loc in imports(text, uri, docs) if key == token[0]]
    return local


def serve(inp=None,out=None):
    inp=inp or sys.stdin.buffer
    out=out or sys.stdout.buffer
    docs={}
    versions={}
    disk={}
    def send(**msg):
        body=json.dumps(dict(jsonrpc='2.0',**msg)).encode()
        out.write(f'Content-Length: {len(body)}\r\n\r\n'.encode()+body)
        out.flush()
    while True:
        length=None
        while True:
            h=inp.readline(8192)
            if not h: return
            if not h.strip():break
            if h.lower().startswith(b'content-length:'):length=int(h.split(b':',1)[1])
        if length is None or not 0<length<=2**22:return
        msg=json.loads(inp.read(length))
        method=msg.get('method')
        p=msg.get('params') or {}
        doc=p.get('textDocument',{})
        uri=doc.get('uri')
        result=None
        if method=='initialize':
            result={'capabilities':{'textDocumentSync':1,'hoverProvider':True,'definitionProvider':True,'referencesProvider':True,'documentFormattingProvider':True,'renameProvider':True,'documentSymbolProvider':True,'completionProvider':{'triggerCharacters':['.',':']}}}
        elif method=='exit':return
        elif method=='rootbit/index':
            path=p['uri']
            if 'text' in p:
                disk[path]=p['text']
                if path not in versions:
                    docs[path]=p['text']
            else:
                disk.pop(path,None)
                if path not in versions:
                    docs.pop(path,None)
        elif method=='rootbit/refresh':
            for path,version in versions.items():
                send(method='textDocument/publishDiagnostics',params=dict(
                    uri=path,version=version,diagnostics=project_issues(path,docs)))
        elif method in ('textDocument/didOpen','textDocument/didChange','textDocument/didClose'):
            if method.endswith('didClose'):
                if uri in disk:
                    docs[uri]=disk[uri]
                else:
                    docs.pop(uri,None)
                issues=[]
            else:
                docs[uri]=doc['text'] if 'text' in doc else p['contentChanges'][-1]['text']
                versions[uri]=doc.get('version')
                issues=project_issues(uri,docs)
            if method.endswith('didClose'):
                versions.pop(uri,None)
            if uri.endswith('/Rootbit.lock') or '/vendor/' in uri:
                base=uri.rsplit('/Rootbit.lock',1)[0] if uri.endswith('/Rootbit.lock') else uri.rsplit('/vendor/',1)[0]
                for path in versions:
                    if path.startswith(base+'/src/'):
                        send(method='textDocument/publishDiagnostics',params=dict(
                            uri=path,version=versions[path],diagnostics=project_issues(path,docs)))
            send(method='textDocument/publishDiagnostics',params=dict(uri=uri,version=doc.get('version'),diagnostics=issues))
        elif method=='textDocument/hover':
            text=docs.get(uri,'')
            found=jump(text,uri,p['position'],docs)
            if found:
                row=found[0]['range']['start']['line']
                result={'contents':{'kind':'plaintext','value':docs[found[0]['uri']].split('\n')[row].strip()}}
        elif method=='textDocument/definition':
            result=jump(docs.get(uri,''),uri,p['position'],docs)
        elif method=='textDocument/formatting':
            result=format_edits(docs.get(uri,''))
        elif method=='textDocument/rename':
            result=rename(docs.get(uri,''),uri,p['position'],p['newName'])
        elif method=='textDocument/references':
            result=project_refs(uri,p['position'],docs,
                              p.get('context',{}).get('includeDeclaration',False))
        elif method=='textDocument/documentSymbol':
            result=[dict(name=k,kind=13,location=v) for k,v in locations(docs.get(uri,''),uri)]
        elif method=='textDocument/completion':
            text=docs.get(uri,'')
            pos=p['position']
            lines=text.split('\n')
            line=lines[pos['line']] if 0<=pos['line']<len(lines) else ''
            prefix=line.encode('utf-16-le')[:2*pos['character']].decode('utf-16-le','ignore')
            options=set() if re.search(r'::\w*$',prefix) else set(completions(text,prefix))
            details={}
            if re.search(r'(?m)^\s*use\s+',text):
                for name,loc in imports(text,uri,docs):
                    module,_,item=name.rpartition('::')
                    if (not module and not re.search(r'::\w*$',prefix)) or (module and re.search(r'\b'+re.escape(module)+r'::\w*$', prefix)):
                        options.add(item)
                        details[item]=docs[loc['uri']].split('\n')[loc['range']['start']['line']].strip()
            result=[{'label':k,'detail':details.get(k,'')} for k in sorted(options)]
        elif method!='shutdown' and 'id' in msg:
            send(id=msg['id'],error=dict(code=-32601,message='Unsupported method'))
            continue
        if 'id' in msg:send(id=msg['id'],result=result)
