"""Read-only Solana upgradeable loader inventory. Never executes remote code."""
import base64
import hashlib
import json
import time
import os
import tempfile
import urllib.error
import urllib.request
from .sbpf import elf
from . import __version__

LOADER = 'BPFLoaderUpgradeab1e11111111111111111111111'
NETWORKS = ('mainnet-beta','devnet')
ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
HEADER = elf(b'')[:96]


def address(data):
    if len(data)!=32:
        raise ValueError('invalid address')
    n = int.from_bytes(data,'big')
    s = ''
    while n:
        n,k = divmod(n,58)
        s = ALPHABET[k]+s
    return '1'*(32-len(data.lstrip(b'\0')))+s


def rpc(network,method,params):
    if network not in NETWORKS:
        raise ValueError('unknown network')
    url = 'https://api.'+network+'.solana.com'
    payload = json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)).encode()
    req = urllib.request.Request(url,payload,{'Content-Type':'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=90) as response:
                raw = response.read(128*1024*1024)
                if response.read(1):
                    raise ValueError('inventory exceeds 128 MiB')
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in (429,502,503,504) or attempt==3:
                raise
            time.sleep(3*2**attempt)
    result = json.loads(raw)
    if 'error' in result:
        raise ValueError(str(result['error'])[:300])
    return result['result']


def data(account):
    if not account or account['owner']!=LOADER:
        raise ValueError('expected upgradeable loader account')
    return base64.b64decode(account['data'][0],validate=True)


def normalize(raw):
    if raw[:96]!=HEADER or len(raw)<128:
        return None
    n = int.from_bytes(raw[96:104],'little')
    if not n or n%8 or n>len(raw)-120 or any(raw[120+n:]):
        return None
    code = raw[120:120+n]
    return raw[:120+n] if elf(code)==raw[:120+n] else None


def match(offset,value):
    return dict(memcmp=dict(offset=offset,bytes=base64.b64encode(value).decode(),encoding='base64'))


def query(network,filters,length):
    opts = dict(encoding='base64',commitment='finalized',withContext=True,
                filters=filters,dataSlice=dict(offset=0,length=length))
    return rpc(network,'getProgramAccounts',[LOADER,opts])


def digest(b):
    return hashlib.sha256(b).hexdigest()


def inspect(network,key):
    if not 32<=len(key)<=44 or not all(c in ALPHABET for c in key):
        raise ValueError('invalid program ID')
    opts = dict(encoding='base64',commitment='finalized')
    p = rpc(network,'getAccountInfo',[key,opts])['value']
    state = data(p)
    if not p['executable'] or len(state)!=36 or state[:4]!=b'\x02\0\0\0':
        raise ValueError('expected executable program')
    pointer = address(state[4:])
    pair = rpc(network,'getMultipleAccounts',[[key,pointer],opts])
    program,account = pair['value']
    raw = data(account)
    if data(program)!=state or not program['executable'] or raw[:4]!=b'\x03\0\0\0' or account['executable']:
        raise ValueError('inconsistent ProgramData')
    binary = normalize(raw[45:])
    return dict(network=network,program=key,programData=pointer,
                observedSlot=pair['context']['slot'],deploySlot=int.from_bytes(raw[4:12],'little'),
                compatible=binary is not None,elfBytes=len(binary) if binary else None,
                sha256=digest(binary) if binary else None)


def scan(network):
    candidates = query(network,[match(0,b'\x03\0\0\0'),match(45,HEADER)],165)
    ids = {row['pubkey'] for row in candidates['value']}
    rows = []
    slots = []
    if network=='devnet':
        programs = []
        for pointer in sorted(ids):
            time.sleep(2)
            result = query(network,[dict(dataSize=36),dict(memcmp=dict(offset=4,bytes=pointer))],36)
            slots.append(result['context']['slot'])
            programs.extend(result['value'])
        total = None
    else:
        result = query(network,[dict(dataSize=36),match(0,bytes([2,0,0,0]))],36)
        programs = result['value']
        total = len(programs)
        slots.append(result['context']['slot'])
    for item in programs:
        if address(data(item['account'])[4:]) in ids:
            time.sleep(1.3)
            row = inspect(network,item['pubkey'])
            if row['compatible'] and row['programData'] in ids:
                rows.append(row)
    return dict(network=network,slot=candidates['context']['slot'],inventorySlot=max(slots,default=None),
                programs=total,headers=len(ids),candidates=sorted(rows,key=lambda r:r['program']))


def manifest(blob,binary,argv):
    return dict(schema='rootbit-build-1',compiler=__version__,irSha256=digest(blob),
                elfSha256=digest(binary),elfBytes=len(binary),arguments=argv)


def compare(network,key,binary):
    record = inspect(network,key)
    if record['sha256']!=digest(binary):
        raise ValueError('on-chain executable differs from local build')
    return record


def changes(old,new):
    if old['network']!=new['network'] or old['slot']>new['slot']:
        raise ValueError('expected a previous snapshot of the same network')
    def index(snapshot):
        return {r['program']:(r['deploySlot'],r['sha256']) for r in snapshot['candidates']}
    a,b = index(old),index(new)
    return dict(added=sorted(b.keys()-a.keys()),missing=sorted(a.keys()-b.keys()),
                updated=sorted(k for k in a.keys() & b.keys() if a[k]!=b[k]))


def index_once(network,directory):
    """Keep a history and update the gallery file only after a complete scan."""
    directory.mkdir(exist_ok=True,parents=True)
    current = directory/(network+'.json')
    previous = json.loads(current.read_bytes()) if current.exists() else None
    result = scan(network)
    if previous:
        result['changes'] = changes(previous,result)
    history = directory/'history'/network
    history.mkdir(parents=True,exist_ok=True)
    payload = json.dumps(result,indent=2)+'\n'
    with (history/(str(result['slot'])+'.json')).open('x') as entry:
        entry.write(payload)
    with tempfile.NamedTemporaryFile(dir=directory,delete=False,mode='w') as temp:
        temp.write(payload)
    try:
        os.replace(temp.name,current)
    finally:
        if os.path.exists(temp.name):
            os.unlink(temp.name)
    return result


def main(argv):
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(prog='rootbit '+argv[0])
    parser.add_argument('--network',choices=NETWORKS,required=True)
    if argv[0]=='index':
        parser.add_argument('--directory',type=Path,required=True)
        parser.add_argument('--interval',type=int,help='repeat every N seconds (minimum 300)')
    elif argv[0]=='inspect':
        parser.add_argument('--program',required=True)
    else:
        parser.add_argument('--previous',type=Path)
    args = parser.parse_args(argv[1:])
    try:
        if argv[0]=='index':
            if args.interval is not None and args.interval<300:
                parser.error('minimum interval is 300 seconds')
            while True:
                record = index_once(args.network,args.directory)
                print(json.dumps(dict(slot=record['slot'],changes=record.get('changes'))),flush=True)
                if not args.interval:
                    return
                time.sleep(args.interval)
        elif argv[0]=='inspect':
            result = inspect(args.network,args.program)
        else:
            result = scan(args.network)
            if args.previous:
                result['changes'] = changes(json.loads(args.previous.read_bytes()),result)
        print(json.dumps(result,indent=2))
    except (KeyError,ValueError,TypeError,OSError) as exc:
        parser.error(str(exc))
