"""Connect the actual signed branches and limb updates to normalization."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]


def prove(image):
    import z3 as z
    ref = json.loads((ROOT/'reports/4.0-dev6/division.json').read_text())
    if sha256(image).hexdigest() != ref['elf']:
        raise ValueError('different ELF')
    start = ref['wide_pc'] + 58
    code = list(struct.iter_unpack('<BBhi', image[120:]))[start:start+6]
    if code != [(15,34,0,0),(117,0,1,0),(7,2,0,1),(15,0,0,0),(15,68,0,0),(101,4,-6,0)]:
        raise ValueError('different normalization instructions')
    obligations = []

    def check(name, conditions, claim):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(*conditions,z.Not(claim))
        if solver.check() != z.unsat:
            raise ValueError(name+' inconclusive')
        obligations.append(name)

    h,l,d = z.BitVecs('hi lo divisor',64)
    domain = [z.ULT(h,d),d>0]  # signed positive, so d < 2^63
    high = h+h
    # JSGE r0,0 skips the increment when the low limb is signed nonnegative.
    high = z.If(l>=0,high,high+1)
    low,den = l+l,d+d
    check('exact 129-bit dividend doubling',domain,
          z.ZeroExt(1,z.Concat(high,low)) == z.ZeroExt(1,z.Concat(h,l)) << 1)
    check('exact divisor doubling and upper bound',domain,
          z.And(z.ZeroExt(1,den)==z.ZeroExt(1,d)<<1,z.ULT(high,den)))
    check('JSGT back edge or normalized exit',domain,
          z.And(z.UGT(den,d),(den>0)==z.ULT(den,1<<63)))
    # Induction on completed iterations. Every continuation permits another
    # exact doubling, raising the unsigned lower bound from 2^i to 2^(i+1).
    check('initial lower bound',domain,z.UGE(d,1))
    for i in range(63):
        check('rank '+str(i),domain+[z.UGE(d,1<<i)],z.UGE(den,1<<(i+1)))
    check('no continuation beyond 63 iterations',[z.UGE(den,1<<63)],z.Not(den>0))
    n,q,r,b = z.Ints('n q r b')
    check('preserve Euclidean quotient',[b>0,q>=0,r>=0,r<b,n==q*b+r],
          z.And(2*n==q*(2*b)+2*r,2*r>=0,2*r<2*b))
    return dict(elf=ref['elf'],pc=start,solver=z.get_version_string(),
                obligations=obligations,scope='One normalized loop only, unsigned hi < d, signed d > 0')


if __name__=='__main__':
    print(json.dumps(prove(Path(sys.argv[1]).read_bytes()),indent=2))
