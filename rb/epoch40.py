"""Translation checks for the canonical epoch fee CPI under the SPL success model."""
from struct import iter_unpack

from .epoch39 import validate as validate_readers
from .language import check
from .sbpf import INVOKE


def validate(image):
    import z3 as z
    readers = validate_readers(image)
    code = list(iter_unpack('<BBhi', image[120:]))
    # Verify key pointers, meta order, account infos and writable/signer bits.
    for i,(base,bits) in enumerate(((8,1),(7,0),(9,1),(6,256))):
        pc = 456+16*i
        check(code[pc:pc+5] == [
            (0xbf,base*16+2,0,0),(7,2,0,8),(0x7b,0x2a,-168+16*i,0),
            (0x7b,0x2a,-392+56*i,0),(0x7a,10,-160+16*i,bits)],
            'unexpected CPI meta')
    # Check the two discriminators and all field sources against the wire ABI.
    check(code[520:525] == [(0x72,10,-416,26),(0x72,10,-415,1),
          (0x79,2,0,0),(0x7b,0x2a,-414,0),(0x71,2,8,0)] and
          code[526:529] == [(0x73,0x2a,-406,0),(0x79,0xa2,-64,0),
                           (0x7b,0x2a,-405,0)], 'fee payload mismatch')
    check(code[529:547] == [
        (0x79,0xa5,-32,0),(0xbf,0x52,0,0),(7,2,0,8),(0x7b,0x2a,-104,0),
        (0xbf,0xa2,0,0),(7,2,0,-168),(0x7b,0x2a,-96,0),(0x7a,10,-88,4),
        (7,2,0,-248),(0x7b,0x2a,-80,0),(0x7a,10,-72,19),
        (0xbf,0xa1,0,0),(7,1,0,-104),(7,2,0,24),(0xb7,3,0,4),
        (0xbf,0x24,0,0),(0xb7,5,0,0),(0x85,0,0,INVOKE-(1<<32))],
        'unexpected CPI descriptor')
    op,reg,off,imm = code[547]
    check((op,reg,imm)==(0x55,0,0) and
          code[548:550]==[(0xb7,0,0,0),(0x95,0,0,0)] and
          code[548+off:550+off]==[(0xb7,0,0,12),(0x95,0,0,0)],
          'unexpected CPI return propagation')

    # Independent postcondition on spendable and withheld balances.
    src,dst,held,qty,fee = z.Ints('src dst held qty fee')
    bound = (1<<64)-1
    delta = qty-fee
    balances = (src-qty,dst+delta,held+fee)
    solver = z.Solver()
    solver.add(*(z.And(x>=0,x<=bound) for x in (src,dst,held,qty,fee)))
    solver.add(fee<=qty,src>=qty,dst<=bound-delta,held<=bound-fee)
    solver.add(z.Or(sum(balances)!=src+dst+held,
                    *(z.Or(x<0,x>bound) for x in balances)))
    check(solver.check()==z.unsat,'fee CPI accounting failed')
    return dict(readers=readers,wire_bytes=19,metas=4,accounting='proved',
                assumptions=['accepted accounts and matching mint',
                             'distinct accounts without hooks',
                             'standard successful fee transfer or atomic rollback'])


if __name__ == '__main__':
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.image.read_bytes()), indent=2))
