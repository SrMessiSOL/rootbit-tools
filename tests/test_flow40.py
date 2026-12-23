"""Differential checks on locally generated, pinned leaf instructions."""
import json
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'reports/4.0-dev5'
MASK=2**64-1


def leaf(code,pc,reg):
    for _ in range(512):
        op,p,off,k=code[pc]
        pc+=1
        d,s=p&15,p>>4
        b=reg[s] if op&8 else k & MASK
        x=reg[d]
        if op==149:return reg
        if op==24:
            reg[d]=(k&0xffffffff)+(code[pc][3]<<32)
            pc+=1
        elif op%8==5:
            cond={5:True,0x15:x==b,0x55:x!=b,0x3d:x>=b,0xad:x<b,
                  0xc5:x>=1<<63,0x65:0<x<1<<63,0x75:x<1<<63}
            if cond[op]:pc+=off
        elif op==188:reg[d]=b&0xffffffff
        elif op in (191,183):reg[d]=b
        elif op in (7,15):reg[d]=(x+b)&MASK
        elif op in (23,31):reg[d]=(x-b)&MASK
        elif op==47:reg[d]=(x*b)&MASK
        elif op==63:reg[d]=x//b
        elif op==159:reg[d]=x%b
        elif op==103:reg[d]=(x<<b)&MASK
        elif op==119:reg[d]=x>>b
        elif op==87:reg[d]=x&b
        else:raise AssertionError(op)
    raise AssertionError('unterminated leaf')


@unittest.skipUnless(find_spec('z3'),'requires verifier')
class Flow(unittest.TestCase):
    def test_certificates(self):
        from rb.flow40 import synthesize
        from rb.range40 import prove
        self.assertEqual(synthesize()[0],(37,2,3))
        self.assertEqual(synthesize((10,1,1,1))[0],(21,1,1))
        self.assertEqual(prove()['obligations'],json.loads((REPORT/'division.json').read_text())['obligations'])

    def test_linked(self):
        from rb.translation40 import validate
        from rb.ir import encode
        from hashlib import sha256
        src=ROOT/'bench38/finance.root'
        pins=json.loads((REPORT/'selection.json').read_text())['profiles']
        for profile in ('flow40','range40','native40'):
            with self.subTest(profile=profile),tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'test.so'
                subprocess.run([sys.executable,'-B','rootbit.py','--finance40',profile,src,'-o',path],
                               cwd=ROOT,check=True)
                image=path.read_bytes()
                self.assertEqual(sha256(image).hexdigest(),next(p['sha256'] for p in pins if p['profile']==profile))
                if profile=='flow40':
                    self.assertEqual(validate(encode(src.read_text()),image)['pair_terminal_paths'],{2:8,6:10})
                code=list(struct.iter_unpack('<BBhi',image[120:]))
                start=next(i for i,t in enumerate(code) if t==(24,9,0,0) and code[i+1][3]==1)
                rng=random.Random(4005)
                for i in range(2500):
                    d=rng.getrandbits(64) or 1
                    if i%2:d=max(1,min(MASK,2**rng.choice([0,16,31,32,42,48,63,64])+rng.choice([-1,0,1])))
                    a=rng.randrange(d+1)
                    y=rng.getrandbits(64)
                    for rounding in (0,1):
                        result=leaf(code,start,[0,0,a,y,d,rounding,0,0,0,0])
                        self.assertEqual(result[0],(a*y+rounding*(d-1))//d)
                    if d<2**42:
                        result=leaf(code,len(code)-17,[d,0,0,a>>21,a%(1<<21),0,y,0,0,a])
                        self.assertEqual(result[5],a*y//d)
