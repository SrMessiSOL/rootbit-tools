"""Read-only activity sample for the public upgradeable-loader inventory."""
import datetime
import json
import time
from .observatory import rpc, data, address, normalize, digest


def authority(network, row):
    result = rpc(network,'getMultipleAccounts',[[row['program'],row['programData']],
        dict(commitment='finalized',encoding='base64')])
    program,account = result['value']
    pointer = data(program)
    raw = data(account)
    if (not program['executable'] or pointer[:4]!=bytes([2,0,0,0]) or
        address(pointer[4:])!=row['programData'] or raw[:4]!=bytes([3,0,0,0]) or
        len(raw)<45 or raw[12] not in (0,1) or account['executable'] or
        int.from_bytes(raw[4:12],'little')!=row['deploySlot']):
        raise ValueError('program changed, refresh inventory')
    code = normalize(raw[45:])
    if not code or digest(code)!=row['sha256']:
        raise ValueError('executable changed')
    return dict(authority=address(raw[13:45]) if raw[12] else None,authoritySlot=result['context']['slot'])


def summarize(key,transactions):
    payers = set()
    calls = failures = metered = units = 0
    for tx in transactions:
        if not tx or not tx.get('meta'):
            continue
        meta = tx['meta']
        logs = meta.get('logMessages') or []
        if not any(line.startswith('Program '+key+' invoke [') for line in logs):
            continue
        calls += 1
        failures += int(meta['err'] is not None)
        payers.add(tx['transaction']['message']['accountKeys'][0]['pubkey'])
        if isinstance(meta.get('computeUnitsConsumed'),int):
            metered += 1
            units += meta['computeUnitsConsumed']
    return dict(invokingTransactions=calls,failed=failures,distinctFeePayers=len(payers),
                metered=metered,totalTransactionCU=units,
                meanTransactionCU=round(units/metered,1) if metered else None)


def sample(network,row,limit=10):
    if not 1<=limit<=20:
        raise ValueError('limit must be 1 to 20')
    key = row['program']
    state = authority(network,row)
    signatures = rpc(network,'getSignaturesForAddress',[key,dict(limit=limit,commitment='finalized')])
    txs = []
    for signature in signatures:
        time.sleep(1.25)
        txs.append(rpc(network,'getTransaction',[signature['signature'],
                    dict(encoding='jsonParsed',commitment='finalized',maxSupportedTransactionVersion=0)]))
    return dict(**state,**summarize(key,txs),program=key,network=network,sha256=row['sha256'],
                sampledAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                signatures=[s['signature'] for s in signatures],available=sum(bool(t and t.get('meta')) for t in txs))


def main(argv):
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(prog='rootbit activity')
    parser.add_argument('snapshot',type=Path)
    parser.add_argument('--limit',type=int,default=10)
    args = parser.parse_args(argv)
    snapshot = json.loads(args.snapshot.read_bytes())
    print(json.dumps([sample(snapshot['network'],row,args.limit) for row in snapshot['candidates']],indent=2))


def statement(row,authority_id,repository,commit):
    """Canonical UTF-8 message. Never handles a wallet secret."""
    import re
    if not re.fullmatch(r'https://github\.com/[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*',repository):
        raise ValueError('expected a public GitHub repository URL')
    if not re.fullmatch('[a-f0-9]{40}',commit):
        raise ValueError('expected a full source revision')
    if not authority_id or not row['compatible']:
        raise ValueError('requires a current upgrade authority and compatible executable')
    return json.dumps(dict(schema='rootbit-author-1',network=row['network'],
        program=row['program'],elf=row['sha256'],slot=row['deploySlot'],
        authority=authority_id,repository=repository,commit=commit),
        sort_keys=True,separators=(',',':')).encode()


def verify_signature(message,signer,signature):
    import base64
    from .observatory import ALPHABET,address
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    n=0
    for c in signer:
        n=n*58+ALPHABET.index(c)
    key=n.to_bytes(32,'big')
    if address(key)!=signer:
        raise ValueError('invalid authority')
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(signature,validate=True),message)
    except InvalidSignature as exc:
        raise ValueError('signature does not match the current declaration') from exc


def claim(argv):
    import argparse
    from .observatory import inspect, NETWORKS
    parser=argparse.ArgumentParser(prog='rootbit claim')
    parser.add_argument('--network',choices=NETWORKS,required=True)
    for name in ['program','repository','commit']:
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--signature',help='base64 Ed25519 signature over the exact message')
    args=parser.parse_args(argv)
    try:
        row=inspect(args.network,args.program)
        signer=authority(args.network,row)['authority']
        msg=statement(row,signer,args.repository,args.commit)
        if args.signature is None:
            print(msg.decode(),end='')
            return
        verify_signature(msg,signer,args.signature)
        print(json.dumps(dict(declaration=json.loads(msg),signature=args.signature,
                              status='authority-signed',sourceVerified=False),indent=2))
    except ImportError:
        parser.error('signature verification requires the optional cryptography dependency')
    except (OSError,ValueError,KeyError) as exc:
        parser.error(str(exc))
