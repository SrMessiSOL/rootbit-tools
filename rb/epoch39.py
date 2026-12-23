"""Local obligations for the canonical epoch_fee program after account checks."""
from hashlib import sha256
from struct import iter_unpack
from .language import check


def validate(binary):
    import z3 as z
    check(sha256(binary).hexdigest() ==
          '6c89a254ac3a50ca6bed79eeae68c50dc6e1dcce241f090e02ce047aee6e67b2',
          'unrecognized epoch fee image')
    code = list(iter_unpack('<BBhi', binary[120:]))
    # Verify that all readers use the same bounded TransferFeeConfig
    # search and field bounds. The first matching record wins.
    for start, offset, size, dest in [(232,90,8,-40), (261,80,8,-48),
                                      (290,88,2,-56), (323,98,8,-48),
                                      (352,106,2,-56)]:
        block = code[start:start+29]
        for j, (op, pair, off, k) in enumerate(block[:24]):
            # Relocate external error branches before comparing readers.
            if j in (7,10,11,15,20,23):
                off += start-232
            check((op,pair,off,k)==code[232+j], 'different TLV scanner')
        check(block[24][::3] == (0xa5,offset+size) and
              block[25] == (0x79 if size == 8 else 0x69,0x22,offset+4,0)
              and block[28] == (0x7b,0x2a,dest,0), 'invalid field access')
    check(code[319:323] == [(0x79,0xa5,-24,0),(0x79,0x52,104,0),
                            (0x79,0xa3,-40,0),(0xad,0x32,58,0)], 'epoch dispatch')
    solver = z.Solver()
    solver.set(timeout=10000)

    def prove(hypotheses, goal):
        solver.push()
        solver.add(*hypotheses, z.Not(goal))
        check(solver.check() == z.unsat, 'epoch obligation failed or inconclusive')
        solver.pop()

    # Inductive TLV invariant. The cursor is relative to account data.
    p, n, length = z.Ints('cursor length record_size')
    valid = [p >= 166, n >= p+4, n <= 10485760, length >= 0, length <= 65535]
    remaining = n-p-4
    prove(valid, (remaining >= length) == (p+4+length <= n))
    prove(valid+[remaining >= length], z.And(p+4+length > p,
          n-(p+4+length) == remaining-length))
    for required in (88,90,98,106,108):
        prove(valid+[remaining >= length, length >= required], p+4+required <= n)

    epoch, activation, old, new = z.BitVecs('epoch activation old new', 64)
    # Fall-through executes the two new-field writes. Branch skips both.
    prove([], z.If(z.ULT(epoch,activation),old,new) ==
          z.If(z.UGE(epoch,activation),new,old))
    q,r,b,cap = z.Ints('whole remainder bps cap')
    maximum = 2**64-1
    amount = 10000*q+r
    domain = [q>=0,r>=0,r<10000,amount<=maximum,b>=0,b<=10000,
              cap>=0,cap<=maximum]
    partial = r*b+9999
    rounded = q*b + partial/10000
    prove(domain, z.And(partial<=maximum, q*b<=maximum, rounded<=amount,
          rounded*10000>=amount*b, (rounded-1)*10000<amount*b))
    prove(domain, z.If(rounded<=cap,rounded,cap) ==
          z.If(amount*b>10000*cap,cap,rounded))
    return 'proved scanner bounds, epoch selection and capped fee arithmetic'
