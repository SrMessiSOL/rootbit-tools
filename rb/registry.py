"""Static registry client. No network unless the user supplies an HTTPS URL."""
import json,re,tempfile,pkgutil
from pathlib import Path
from .project import validate,read,change,MAX_SOURCE,unique_entries
from .language import check,ident

def fetch(base,file):
    if base=='builtin':
        data=pkgutil.get_data('rb','stdlib/'+file)
        check(data is not None,'missing bundled registry file')
        return data
    if '://' not in base:return read(Path(base)/file)
    from urllib.request import build_opener,HTTPRedirectHandler
    from urllib.parse import urlsplit
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self,*args):return None
    url=urlsplit(base)
    check(url.scheme=='https' and url.hostname and not (url.query or url.fragment or url.username or url.password),'expected HTTPS registry root')
    with build_opener(NoRedirect).open(base.rstrip('/')+'/'+file,timeout=15) as r:
        data=r.read(MAX_SOURCE+1)
        check(len(data)<=MAX_SOURCE,'registry response too large')
        return data

def index(base):
    entries=json.loads(fetch(base,'index.json'), object_pairs_hook=unique_entries)
    check(isinstance(entries,dict) and len(entries)<=2000,'invalid registry index')
    for spec,h in entries.items():
        check(re.fullmatch(r'[a-z][a-z0-9_]{0,47}@[0-9]+\.[0-9]+\.[0-9]+',spec),'invalid registry package')
        check(isinstance(h,str) and re.fullmatch('[a-f0-9]{64}',h),'invalid digest')
    return entries

def install(folder,base,spec,pin=None, *, quiet=False):
    versions=index(base)
    check(spec in versions,'expected an exact name@version from the registry')
    digest=versions[spec]
    check('://' not in base or pin,'HTTPS installs require --sha256 from a trusted source')
    check(not pin or digest==pin,'incorrect registry pin')
    name=ident(spec.split('@')[0])
    data=fetch(base,name+'.root' if base=='builtin' else digest+'.root')
    check(validate(data)==digest,'download integrity failure')
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/(name+'.root')
        f.write_bytes(data)
        change(folder,source=f)
    if not quiet:
        print(spec,digest)
