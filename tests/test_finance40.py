from importlib.util import find_spec
import random
import unittest

from rb.finance40 import digit, route
from rb.sbpf import Assembler


def machine(block, registers):
    """Independent interpreter for arithmetic blocks. Reject unknown effects."""
    mask = 2**64-1
    r = dict(registers)
    pc = 0
    fuel = 512
    while pc < len(block.insns):
        fuel -= 1
        if not fuel:
            raise AssertionError('non-terminating arithmetic block')
        op, d, s, target, imm, _ = block.insns[pc]
        pc += 1
        if op == 0x95:
            return r
        if op == 0xbf:
            r[d] = r[s]
            continue
        b = r[s] if op & 8 else imm
        if op in (0x3d,0xad,0x55,0xc5,0x75,0x65,0x35):
            if {0x3d:r[d]>=b,0xad:r[d]<b,0x55:r[d]!=b,0xc5:r[d]>=2**63,0x75:r[d]<2**63,
                0x65:0<r[d]<2**63,0x35:r[d]>=b}[op]:
                if target not in block.labels:
                    return target,r
                pc = block.labels[target]
            continue
        if op in (0x07,0x0f):
            v = r[d]+b
        elif op in (0x17,0x1f):
            v = r[d]-b
        elif op == 0x2f:
            v = r[d]*b
        elif op == 0x3f:
            v = r[d]//b
        elif op == 0x9f:
            v = r[d]%b
        elif op == 0x77:
            v = r[d]>>b
        elif op == 0x57:
            v = r[d]&b
        elif op == 0x67:
            v = r[d]<<b
        else:
            raise AssertionError(hex(op))
        r[d] = v & mask
    return 'wide37',r


class Quotient(unittest.TestCase):
    def test_quotient_digits(self):
        block = Assembler()
        digit(block)
        rng = random.Random(4001)
        base = 2**32
        for i in range(50000):
            d = rng.choice([2**63,2**64-1,2**63+base-1,rng.randrange(2**63,2**64)])
            h = rng.choice([0,d-1,rng.randrange(d)])
            low = rng.randrange(base)
            r = machine(block,{2:h,3:d//base,4:d%base,6:low,9:d//base*base})
            self.assertEqual((r[5],r[2]),divmod(h*base+low,d))

    def test_small_divisor(self):
        b = 2**32
        rng = random.Random(4002)
        for split in (True,False):
            block = Assembler()
            route(block,split)
            for i in range(12000):
                d = rng.choice([1,2,b//2-1,b//2,b-1,rng.randrange(1,b)])
                h = rng.randrange(d)
                lo = rng.randrange(b*b)
                result = machine(block,{2:h,0:lo,4:d,9:b})
                if split or h == 0:
                    self.assertEqual(result[0], (h*b*b+lo)//d)
                else:
                    name,r = result
                    self.assertEqual(name,'ready37' if d>=b//2 else 'wide37')
                    self.assertEqual((r[2]*b*b+r[0],r[4]),((h*b*b+lo)*b,d*b))

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_correction_bound(self):
        import z3 as z
        # B=2^32. For h<d, qhat=floor(h/d_hi) <= B+1.
        # The uncorrected residual is rem*B+word-qhat*d_lo.
        # (B+1)(B-1) < 2*d, so at most two additions of d suffice.
        b = 2**32
        hi,lo,q,rem,word = z.Ints('hi lo q rem word')
        d = hi*b+lo
        s = z.Solver()
        s.set(timeout=15000)
        s.add(hi>=b//2,hi<b,lo>=0,lo<b,word>=0,word<b,
              q>=0,rem>=0,rem<hi,q*hi+rem<d)
        error = rem*b+word-q*lo
        s.add(z.Or(q>b+1,error< -2*d,error>=d))
        self.assertEqual(s.check(),z.unsat)

    @unittest.skipUnless(find_spec('z3'), 'requires verifier')
    def test_compact_rebuild(self):
        import hashlib
        import subprocess
        import sys
        from pathlib import Path
        from tempfile import TemporaryDirectory
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)/'kernel.so'
            subprocess.run([sys.executable, '-B', 'rootbit.py', '--finance40',
                            'compact', 'bench38/finance.root', '-o', dest],
                           cwd=root,check=True)
            artifact = dest.read_bytes()
        self.assertEqual(hashlib.sha256(artifact).hexdigest(),
                         '30f586ac11ee27c0fe7fda212352fb1d420ef5ceac4a6c42617d7d42adc09571')


class PairedRatios(unittest.TestCase):
    def test_radix_and_normalization(self):
        from rb.paired40 import radix22, shift_normalize
        short,shift = Assembler(),Assembler()
        radix22(short)
        shift_normalize(shift)
        rng = random.Random(4100)
        B = 2**64
        for i in range(20000):
            d = rng.choice([1,2**22,2**22+1,2**42-1,2**42,2**63-1,2**63,
                            B-1,rng.randrange(1,B)])
            high = rng.choice([0,d-1,min(d-1,2**22),min(d-1,2**22-1),rng.randrange(d)])
            low = rng.choice([0,B-1,rng.randrange(B)])
            result = machine(short,{2:high,0:low,4:d})
            if isinstance(result,dict):
                self.assertEqual(result[0],(high*B+low)//d)
                continue
            tag,regs = result
            if tag == 'wide37':
                self.assertTrue(2**22 < d < 2**63)
                _,regs = machine(shift,regs)
            else:
                self.assertEqual(tag,'ready37')
            self.assertTrue(B//2 <= regs[4] < B)
            self.assertEqual((regs[2]*B+regs[0])*d,(high*B+low)*regs[4])

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_radix_bounds(self):
        import z3 as z
        # Euclidean definitions of both partial divisions.
        d,h,l,t,q,r,v,s = z.Ints('d h l t q r v s')
        top = h*2**42+l
        bottom = r*2**22+t
        solver = z.Solver()
        solver.set(timeout=12000)
        solver.add(d>0,d<2**42,h>=0,h<d,h<2**22,l>=0,l<2**42,t>=0,t<2**22,
                   top==q*d+r,bottom==v*d+s,r>=0,r<d,s>=0,s<d)
        solver.add(z.Or(top>=2**64,bottom>=2**64,q>=2**42,v>=2**22,
                        top*2**22+t!=(q*2**22+v)*d+s))
        self.assertEqual(solver.check(),z.unsat)

    @unittest.skipUnless(find_spec('z3'),'requires verifier')
    def test_scale_and_pair(self):
        import z3 as z
        x,y,d,k,q,r=z.Ints('x y d k q r')
        m=2**64-1
        solver=z.Solver()
        solver.set(timeout=12000)
        solver.add(0<=x,x<=d,0<=y,y<=m,d>=1,d<=m,k>=1,d*k<=m,
                   x*y==q*d+r,0<=r,r<d)
        solver.add(z.Or(x*k>m,q>m,(x*k)*y!=q*(d*k)+r*k,r*k>=d*k))
        self.assertEqual(solver.check(),z.unsat)

    @unittest.skipUnless(find_spec('z3'), 'requires verifier')
    def test_selected_profile(self):
        from hashlib import sha256
        from pathlib import Path
        import json
        import subprocess
        import sys
        import tempfile
        root = Path(__file__).resolve().parents[1]
        training = json.loads((root/'reports/4.0-dev2/training.json').read_text())
        best = min((p for p in training['profiles'] if p['bytes'] < 6000),
                   key=lambda p: (p['mean'],p['p95'],p['maximum'],p['bytes']))
        self.assertEqual(training['selected'],best['profile'])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'kernel.so'
            subprocess.run([sys.executable,'-B','rootbit.py','--finance40',best['profile'],
                            'bench38/finance.root','-o',path],cwd=root,check=True)
            self.assertEqual(sha256(path.read_bytes()).hexdigest(),best['sha256'])
