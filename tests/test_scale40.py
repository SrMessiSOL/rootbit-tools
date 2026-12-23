import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec

from rb.compiler import Compiler
from rb.dev import simulate
from rb.language import Program
from rb.ir import encode

ROOT = Path(__file__).resolve().parents[1]
M = 1<<64


class General(unittest.TestCase):
    def compile(self, expression, enabled=True):
        program = f'program independent\ninput x:u64 y:u64 d:u64\naccount state mut owned n:u64\nstate.n = {expression}\naccept'
        c = Compiler(Program(encode(program)))
        c.ratio40 = enabled
        return c,c.build()[0]

    def test_variable(self):
        rng=random.Random(40503)
        for op in ('muldiv','muldiv_up','muldiv_strict'):
            c,elf=self.compile(op+'(x,y,d)')
            for _ in range(300):
                d=rng.choice([0,1,2**32,2**42,2**48,M//2,M-1,rng.randrange(1,M)])
                x=rng.randint(0,d)
                y=rng.randrange(M)
                bias={'muldiv':0,'muldiv_up':d-1,'muldiv_strict':-1}[op]
                v=(x*y+bias)//d if d else -1
                ok=0<=v<M
                simulate(c,elf,dict(inputs=dict(x=x,y=y,d=d),accounts={'state':{'n':3}},
                                    status=0 if ok else 11,expect={'state.n':v if ok else 3}))

    def test_literal(self):
        for op in ('muldiv','muldiv_up'):
            for y,d in [(3,7),(0,10),(M-1,M-1),(99,2**31-1)]:
                expr=f'{op}({y},x,{d})'
                c,elf=self.compile(expr)
                self.assertLess(len(elf),len(self.compile(expr,False)[1]))
                for x in (0,1,M-1,M//2):
                    v=(x*y+(d-1 if op=='muldiv_up' else 0))//d
                    simulate(c,elf,dict(inputs=dict(x=x,y=0,d=0),accounts={'state':{'n':0}},
                                        expect={'state.n':v}))
        for expr in ('muldiv(x+1,0,2)','muldiv(x,0,0)','muldiv(x+1,2,2)'):
            c,elf=self.compile(expr)
            simulate(c,elf,dict(inputs=dict(x=M-1,y=0,d=1),accounts={'state':{'n':7}},
                                status=11,expect={'state.n':7}))


@unittest.skipUnless(find_spec('z3'), 'Z3 required for translation validation')
class Certificates(unittest.TestCase):
    def test_variants(self):
        from rb.scaleproof40 import prove
        from rb.translation40 import validate
        self.assertEqual(len(prove()),7)
        source=ROOT/'bench38/finance.root'
        blob=encode(source.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'finance.so'
            for profile,name in [('reuse40','reuse'),('bands40','paired'),('balanced-bands40','balanced')]:
                with self.subTest(profile=profile):
                    subprocess.run([sys.executable,'-B','rootbit.py','--finance40',profile,
                                    str(source),'-o',str(target)],cwd=ROOT,check=True,stdout=subprocess.PIPE)
                    binary=target.read_bytes()
                    expected=json.loads((ROOT/f'reports/c05/verified/{name}-proof.json').read_text())
                    self.assertEqual(json.loads(json.dumps(validate(blob,binary))),expected)
                    damaged=bytearray(binary)
                    damaged[120+660*8+4]^=1
                    with self.assertRaises(ValueError):
                        validate(blob,bytes(damaged))
                    if profile!='reuse40':
                        from hashlib import sha256
                        from rb.sbpf import Assembler
                        from rb.scale40 import corrected_digits
                        leaf=binary[120+598*8:120+703*8]
                        prefix=bytearray(leaf[:64*8])
                        self.assertEqual(prefix[210:212],b'\x4c\0')
                        prefix[210]+=4  # relocate the error exit back to C04
                        self.assertEqual(sha256(prefix).hexdigest(),
                            '65706565375ad49de49f83208e8b5aa2c5513041cf2c6038f2b6fda58a0ce766')
                        asm=Assembler()
                        corrected_digits(asm)
                        self.assertEqual(asm.encode_linked()[0],leaf[64*8:-16])
