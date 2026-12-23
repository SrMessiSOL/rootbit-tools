"""Standalone trusted native client smoke test. Run offline with node and rustc."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = """program probe
input tag:u8 amount:u64 recipient:pubkey
account authority signer
account state mut owned value:u64
state.value = amount
accept
"""
JS = """
import {encode,instruction} from './probe.mjs';
import assert from 'node:assert/strict';
const web3 = {
  PublicKey:class {constructor(x){this.x=x} toBase58(){return this.x}},
  TransactionInstruction:class {constructor(x){Object.assign(this,x)}}
};
const args={tag:255,amount:0n,recipient:Uint8Array.from({length:32},(_,i)=>i)};
const ix=instruction(web3,'p',{state:'s',authority:'a'},args);
assert.deepEqual(ix.keys.map(k=>[k.pubkey.x,k.isSigner,k.isWritable]),
                 [['a',true,false],['s',false,true]]);
assert.throws(()=>instruction(web3,'p',{state:'a',authority:'a'},args));
for(const diff of [{amount:2**53},{amount:-1n},{amount:2n**64n},{tag:256},{recipient:new Uint8Array(31)}])
  assert.throws(()=>encode({...args,...diff}));
for(const s of process.argv.slice(2))
  process.stdout.write(encode({...args,amount:BigInt(s)}));
"""
RS = """
fn main(){
    use std::io::Write;
    let m=checked_metas(&Accounts{key_state:[2;32],key_authority:[1;32]}).unwrap();
    assert_eq!(m.len(),2);
    assert_eq!((m[0].key,m[0].signer,m[0].writable),([1;32],true,false));
    assert_eq!((m[1].key,m[1].signer,m[1].writable),([2;32],false,true));
    assert!(checked_metas(&Accounts{key_state:[1;32],key_authority:[1;32]}).is_err());
    for s in std::env::args().skip(1) {
        let a=Args{arg_tag:255,arg_amount:s.parse().unwrap(),arg_recipient:std::array::from_fn(|i|i as u8)};
        std::io::stdout().write_all(&checked_encode(&a).unwrap()).unwrap();
    }
}
"""
values = [0,1,255,256,2**32,2**53-1,2**53+1,2**64-1]
expected = b''.join(struct.pack('<BQ32s',255,n,bytes(range(32))) for n in values)
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    def run(*cmd):
        return subprocess.check_output(cmd,cwd=work,timeout=60)
    (work/'probe.root').write_text(SOURCE)
    for fmt in ('mjs','rs'):
        run(sys.executable,'-B',ROOT/'rootbit.py','build','probe.root','--emit',fmt,'-o','probe.'+fmt)
    (work/'run.mjs').write_text(JS)
    (work/'run.rs').write_text((work/'probe.rs').read_text()+RS)
    run('rustc','--edition=2021','run.rs','-o','probe')
    for cmd in [('node','run.mjs'),('./probe',)]:
        data = run(*cmd,*map(str,values))
        if data != expected:
            raise ValueError(cmd)
        print(cmd[0],len(data),hashlib.sha256(data).hexdigest())
