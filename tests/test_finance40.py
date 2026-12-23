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
    while pc < len(block.insns):
        op, d, s, target, imm, _ = block.insns[pc]
        pc += 1
        if op == 0x95:
            return r
        if op == 0xbf:
            r[d] = r[s]
            continue
        b = r[s] if op & 8 else imm
        if op in (0x3d,0xad,0x55,0xc5):
            if {0x3d:r[d]>=b,0xad:r[d]<b,0x55:r[d]!=b,0xc5:r[d]>=2**63}[op]:
                if target not in block.labels:
                    return target,r
                pc = block.labels[target]
            continue
        if op == 0x0f:
            v = r[d]+b
        elif op in (0x17,0x1f):
            v = r[d]-b
        elif op == 0x2f:
            v = r[d]*b
        elif op == 0x3f:
            v = r[d]//b
        elif op == 0x9f:
            v = r[d]%b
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
