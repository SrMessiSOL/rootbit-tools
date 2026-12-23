import json
from pathlib import Path
import tempfile
import unittest

from rb import ir, codec
from rb.compiler import Compiler
from rb.language import Program
from rb.dev import simulate
from rb.diagnostics import diagnose

MAX = (1 << 64) - 1


class Semantics(unittest.TestCase):
    def run_cases(self, src, cases):
        for optimize in (False, True):
            c = Compiler(Program(ir.encode(src)), optimize)
            elf, _ = c.build()
            for case in cases:
                with self.subTest(case=case, optimize=optimize):
                    simulate(c, elf, case)

    def test_unsigned(self):
        for op, fn in zip('+-*/%&|^', (int.__add__, int.__sub__, int.__mul__,
                                      int.__floordiv__, int.__mod__, int.__and__,
                                      int.__or__, int.__xor__)):
            cases = []
            for x in (0,1,2,255,2**32,MAX):
                for y in (0,1,2,MAX):
                    try:
                        v = fn(x,y)
                    except ZeroDivisionError:
                        v = -1
                    ok = 0 <= v <= MAX
                    cases.append(dict(inputs=dict(x=x,y=y), accounts={'s':{'v':7}},
                                      status=0 if ok else 11, expect={'s.v':v if ok else 7}))
            self.run_cases(f'program calc\ninput x:u64 y:u64\naccount s mut owned v:u64\ns.v = x {op} y\naccept',cases)

    def test_types(self):
        for kind,expr,values in [('u8','x',[(255,0),(256,11)]),
                                 ('u64','narrow(w)',[(MAX-1,0),(MAX,13)])]:
            wide = 'let w:u128 = x + 1\n' if kind=='u64' else ''
            src = f'program cast\ninput x:u64\naccount s mut owned v:{kind}\n{wide}s.v = {expr}\naccept'
            self.run_cases(src,[dict(inputs={'x':x},accounts={'s':{'v':5}},status=status,
                               expect={'s.v':5 if status else x+bool(wide)}) for x,status in values])

    def test_error_identity(self):
        for compact in (False,True):
            c = Compiler(Program(ir.encode('program limits\nerror Big = 200\ninput x:u8\nrequire x > 0\nrequire x < 2 else Big\naccept')))
            c.compact_errors = compact
            elf,_ = c.build()
            for x,status in [(0,1 if compact else 13),(1,0),(2,200)]:
                simulate(c,elf,dict(inputs={'x':x},status=status))

    def test_diagnostics(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'a.root'
            self.assertEqual(diagnose(path)['code'],'RB200')
            for text,code in [('error Bad = 1','RB201'),('input n:u32','RB203'),
                              ('input n:u8 n:u64','RB203'),('let x = 0\nx = 1','RB204'),
                              ('account s mut owned k:pubkey\ns.k = 1','RB204'),
                              ('if 1 == 1\nlet x = 1\nend\nrequire x == 1','RB204')]:
                path.write_text('program sample\n'+text+'\naccept\n')
                self.assertEqual(diagnose(path)['code'],code,text)
            path.write_text('program sample\naccept\n')
            self.assertIsNone(diagnose(path))
            path = path.with_suffix('.rbb')
            path.write_bytes(b'RB\x06\x02')
            self.assertEqual(diagnose(path)['code'],'RB202')

    def test_wire(self):
        vectors = Path(__file__).resolve().parents[1]/'reports/c02/wire.json'
        heads, tags = set(),set()
        for row in json.loads(vectors.read_text()):
            for key,module in [('tokens',codec),('ir',ir)]:
                data = bytes.fromhex(row[key])
                self.assertEqual(module.encode(row['source']),data)
                self.assertTrue(module.decode(data))
                with self.assertRaises(ValueError):
                    module.decode(data[:-1])
            pos = 4
            def read(size):
                nonlocal pos
                pos += size
                return int.from_bytes(data[pos-size:pos],'little')
            for _ in range(read(2)):
                read(read(2))
            def node():
                tag = read(1)
                tags.add(tag)
                if tag == 1:
                    read(8)
                elif tag in (2,3,4):
                    read(2)
                    if tag == 4:
                        node()
                else:
                    for _ in range(read(1)+(tag==6) if tag in (5,6) else 2):
                        node()
            while pos < len(data):
                heads.add(read(1))
                read(4)
                count = read(2)+read(2)
                expr = read(1)
                read(2*count)
                if expr:
                    node()
            self.assertEqual(pos,len(data))
        self.assertEqual(heads,set(range(19)))
        self.assertEqual(tags,set(range(1,7))|set(range(16,30)))

    def test_range(self):
        src = ('program fees\ntype Bps = u64 0..10000\ninput x:u64\n'
               'account s mut owned v:Bps\ns.v = Bps(x)\naccept')
        self.run_cases(src,[dict(inputs={'x':x},accounts={'s':{'v':v}},
                             status=13 if max(x,v)>10000 else 0,
                             expect={'s.v':v if max(x,v)>10000 else x})
                             for x in (0,10000,10001,MAX) for v in (1,10001)])

    def test_wide(self):
        for op,x,y,expected in [('+',MAX,1,MAX+1),('*',MAX,MAX,MAX*MAX),
                                ('-',MAX,1,MAX-1),('/',MAX,2,MAX//2),('%',MAX,2,1)]:
            src = f'program math\ninput x:u64 y:u64\naccount s mut owned v:u128\ns.v = x {op} y\naccept'
            self.run_cases(src,[dict(inputs=dict(x=x,y=y),accounts={'s':{'v__rb17lo':0,'v__rb17hi':0}},
                                   expect={'s.v__rb17lo':expected&MAX,'s.v__rb17hi':expected>>64})])

    def test_cli(self):
        import subprocess
        import sys
        cli = Path(__file__).resolve().parents[1]/'rootbit.py'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'sample.root'
            for text,status in [('program demo\naccept',0),('program demo\ninput x:u32\naccept',1)]:
                path.write_text(text)
                proc = subprocess.run([sys.executable,'-B',str(cli),'diagnose',str(path)],
                                      capture_output=True)
                self.assertEqual(proc.returncode,status,proc.stderr)
                self.assertEqual(json.loads(proc.stdout),[diagnose(path)] if status else [])
                self.assertEqual(list(path.parent.iterdir()),[path])

    def test_legacy_table(self):
        words = ('program input account signer mut owned token callee pda fn let var '
                 'require if else end accept invoke write read sign write_sign '
                 'u8 u64 pubkey + - * / % & | ^ == != < > <= >= = : . ( ) [ ] ,')
        blob = (b'RB\x05'+bytes(range(1,len(words.split())+1))+
                b'\xfd\x01x\xfe'+bytes([255])*8+b'\xff\x01z\0')
        self.assertEqual(codec.encode(words+' x 18446744073709551615 "z"'),blob)
        self.assertEqual(codec.decode(blob),[words.split()+['x',str(MAX),'"z"']])
