"""Expand single-parameter product types and scalar matches before type checking."""
import re
from .language import check, ident
from .codec import MAX_SOURCE

TOKEN = r'"(?:[^"\\]|\\.)*"|#.*'
PATH = r'\b\w+(?:\[\d+\])?(?:\.\w+(?:\[\d+\](?=\.))?)+\b'


def expand(text):
    types, paths, output = {}, {}, []
    budget = 16384

    def fields(spec, prefix='', stack=()):
        nonlocal budget
        m = re.fullmatch(r'(\w+)(?:<(\w+)>)?', spec)
        check(m and m[1] in types, 'unknown layout '+spec)
        name, arg = m.groups()
        param, items = types[name]
        check(bool(param)==bool(arg), 'wrong layout arity')
        check(name not in stack and len(stack)<8, 'recursive or deep layout')
        for key, kind in items:
            budget -= 1
            check(budget>=0, 'layout expansion too large')
            if param:
                kind = re.sub(r'\b'+param+r'\b',lambda _:arg,kind)
            path = prefix+key
            array=re.fullmatch(r'(\w+(?:<\w+>)?)\[(\d+)\]',kind)
            if array and array[1].split('<')[0] in types:
                check(len(array[2])<=2 and 1<=int(array[2])<=64,
                      f'line {number}: {path} record count must be 1..64')
                for i in range(int(array[2])):
                    yield from fields(array[1],f'{path}[{i}].',stack+(name,))
            elif kind.split('<')[0] in types:
                yield from fields(kind,path+'.',stack+(name,))
            else:
                yield path, kind

    domains, declarations = {}, {}
    match = None
    for number,raw in enumerate(text.splitlines(),1):
        line = re.sub(TOKEN,lambda m:'' if m[0].startswith('#') else m[0],raw).strip()
        if not line:
            continue
        words = line.split()
        op = words[0]
        if op=='struct':
            m = re.fullmatch(r'(\w+)(?:<(\w+)>)?',words[1]) if len(words)>2 else None
            check(m and m[1] not in types,'bad or duplicate struct')
            name = ident(m[1])
            items = []
            seen = set()
            for field in words[2:]:
                key, _, kind = field.partition(':')
                check(kind and ident(key) not in seen and '__' not in key,'invalid layout field')
                items.append((key,kind))
                seen.add(key)
            types[name]=(m[2],items)
            continue
        if op in ('input','account') and words[-1].startswith(':'):
            root = words[1]+'.' if op=='account' else ''
            words.pop()
            for path,kind in fields(line.split()[-1][1:]):
                flat = path.replace('.','__').replace('[','__').replace(']','')
                paths[root+path] = root+flat
                words.append(flat+':'+kind)
            line = ' '.join(words)
        def resolve(m):
            key=m[0]
            if key.startswith(('"','#')):return key
            if '[' in key and key not in paths:
                raise ValueError(f'line {number}: unknown record field or index {key}')
            return paths.get(key,key)
        line = re.sub(TOKEN+'|'+PATH,resolve,line)
        if words[:2]==['checked','enum'] and len(words)>3:
            domains[words[2]]={words[2]+'.'+variant for variant in words[3:]}
        if op in ('input','account'):
            root = words[1]+'.' if op=='account' and len(words)>1 else ''
            for word in words[2 if root else 1:]:
                key,sep,kind=word.partition(':')
                if sep:
                    declarations[root+key]=kind
        if op=='match':
            check(match is None and re.fullmatch(r'match\s+(?:exhaustive\s+)?\w+(?:\.\w+)?',line),'expected scalar match')
            match = line.split()[-1]
            expected = None
            if len(words)==3:
                expected=domains.get(declarations.get(match))
                check(expected,'exhaustive match needs a checked enum field')
                check(len(expected)<=32,'too many variants')
            seen_cases = set()
            continue
        if op=='case':
            check(match and len(words)==2 and '_' not in seen_cases,'unexpected case')
            key = words[1]
            if expected:
                check(key in expected,'unexpected enum pattern '+key)
            check(key not in seen_cases and len(seen_cases)<32,'duplicate or excessive case')
            if seen_cases:
                output.append('else')
            if key!='_' and not (expected and len(seen_cases)+1==len(expected) and seen_cases):
                check(re.fullmatch(r'(?:0|[1-9]\d*|\w+\.\w+)',key),'expected integer or enum variant')
                output.append(f'if {match} == {key}')
            check(key!='_' or seen_cases,'expected a pattern before default')
            seen_cases.add(key)
            continue
        if match:
            if op=='end':
                if expected:
                    check(seen_cases==expected,'missing cases '+', '.join(sorted(expected-seen_cases)))
                    if len(expected)==1:
                        output.append('end')
                else:
                    check('_' in seen_cases,'match needs case _')
                output.extend(['end']*(len(seen_cases)-1))
                match=None
                continue
            check(seen_cases and op not in ('if','else','for','fn'),'expected flat case body')
        output.append(line)
    check(match is None,'unterminated match')
    result='\n'.join(output)
    check(len(result)<=MAX_SOURCE,'expanded source too large')
    return result
