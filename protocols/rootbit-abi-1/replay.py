"""Offline byte, execution and state comparison for the pinned vault fixture."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from check import HERE, ROOT, load, encode, require

JS = """
import {encode} from './vault.mjs';
for (const a of JSON.parse(process.argv[2]))
  process.stdout.write(encode({...a,amount:BigInt(a.amount),owner:Buffer.from(a.owner,'hex')}));
"""
RS = """
fn main() {
    use std::io::Write;
    for arg in std::env::args().skip(1) {
        let (n,key)=arg.split_once(',').unwrap();
        let args=Args{arg_amount:n.parse().unwrap(),arg_bump:13,arg_owner:[key.parse().unwrap();32]};
        std::io::stdout().write_all(&checked_encode(&args).unwrap()).unwrap();
    }
}
"""


def replay(vm,work):
    def run(*cmd):
        return subprocess.check_output(cmd,cwd=work,timeout=90)
    for fmt in ['idl','rs','mjs','so']:
        run(sys.executable,'-B',ROOT/'rootbit.py','build',HERE/'vault.root','--emit',fmt,'-o','vault.'+fmt)
    doc = load(work/'vault.idl')
    require(doc['errors']==dict(unauthorized=16,insufficient_funds=17,invalid_amount=18))
    require([(a['name'],a['signer'],a['writable']) for a in doc['accounts']] ==
            [('authority',True,True),('delegate',True,False),('vault',False,True),('mint',False,False)])
    pairs = [(25,7),(100,7),(2**63,7),(0,7),(101,7),(25,8),(0,8),(1,8)]
    args = [dict(amount=str(n),bump=13,owner=f'{key:02x}'*32) for n,key in pairs]
    reference = bytes.fromhex(''.join(encode(doc,a) for a in args))
    (work/'run.mjs').write_text(JS)
    (work/'run.rs').write_text((work/'vault.rs').read_text()+RS)
    run('rustc','--edition=2021','run.rs','-o','client')
    clients = dict(python=reference, javascript=run('node','run.mjs',json.dumps(args)),
                   rust=run('./client',*[f'{n},{k}' for n,k in pairs]))
    expected = [(0,75),(0,0),(0,2**63-1),(18,100),(17,100),(16,100),(18,100),(16,0)]
    result = {}
    for name,data in clients.items():
        require(data==reference)
        (work/'client.bin').write_bytes(data)
        rows = [list(map(int,line.split(','))) for line in run(vm).decode().splitlines()]
        require(rows==[[i,*pair] for i,pair in enumerate(expected)])
        result[name] = dict(wire_sha256=sha256(data).hexdigest(), index_status_balance=rows)
    hashes={ext:sha256((work/('vault.'+ext)).read_bytes()).hexdigest() for ext in ['so','idl','rs','mjs']}
    return dict(artifacts=hashes,clients=result)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(replay(Path(sys.argv[1]).resolve(),Path(folder)),indent=2,sort_keys=True))
