"""Check linked paired-ratio blocks against the arithmetic cuts in refinement."""
import z3 as z
from .language import check


def certify(code):
    starts=[i-1 for i,(op,ds,off,k) in enumerate(code) if op==119 and k==42]
    check(len(starts)==1 and starts[0]>=0,'ambiguous ratio block')
    start,=starts
    scaled = code[start+46:start+47] == [(183,2,0,-1)]
    size = 128 if scaled else 150
    block=code[start:start+size]
    check(len(block)==size,'short ratio block')

    def expect(i,*rows):
        if scaled and i>=72:i-=22
        check(block[i:i+len(rows)]==list(rows),'pair control at '+str(i))

    def same(actual,want):
        check(z.is_true(z.simplify(actual==want)),'pair expression mismatch')

    def run(lo,hi,r):
        # No memory effects except the low product in the local frame.
        for i in range(lo,hi):
            op,ds,off,k=block[i-22 if scaled and i>=72 else i]
            d,s=ds&15,ds>>4
            if i==88:
                expect(i,(123,42,-8,0))
                r[-8]=r[2]
                continue
            if i==109:
                expect(i,(121,166,-8,0))
                r[6]=r[-8]
                continue
            check(d in (0,2,3,4,5,6,7,8,9) and off==0,'unexpected pair write')
            b=r[s] if op&8 else z.BitVecVal(k,64)
            if op in (191,183):r[d]=b
            else:
                fn={15:z.BitVecRef.__add__,31:z.BitVecRef.__sub__,47:z.BitVecRef.__mul__,
                    63:z.UDiv,159:z.URem,87:z.BitVecRef.__and__,95:z.BitVecRef.__and__,
                    119:z.LShR,103:z.BitVecRef.__lshift__}
                check(op in fn,'unexpected pair opcode')
                r[d]=fn[op](r[d],b)

    d,a,x,y=z.BitVecs('den paid purchased used',64)
    r={0:d,9:a,6:x,8:y}
    run(0,2,r)
    same(r[2],z.LShR(d,42))
    expect(2,(85,2,41,0))
    wide=r.copy()
    def fraction(v):
        t=z.LShR(a,21)*v
        return (z.UDiv(t,d)<<21)+z.UDiv(v*(a&2097151)+(z.URem(t,d)<<21),d)
    done=[(183,0,0,0),(149,0,0,0)]
    run(3,23,r)
    same(r[7],fraction(z.URem(x,d))+z.UDiv(x,d)*a)
    expect(23,(123,113,104,0))
    run(24,26,r)
    same(r[2],d-y)
    expect(26,(85,2,3,0),(123,33,112,0),*done)
    run(30,41,r)
    same(r[7],fraction(d-y))
    expect(41,(123,113,112,0),*done)

    # Resolve the normalization path for each possible leading bit.
    if scaled:
        # Wide arm has 2**42 <= d < 2**64 and 0 <= a <= d.
        # The same integer scale preserves both ratios and normalizes d.
        den,paid,m,rem=z.Reals('pair_d pair_a pair_m pair_rem')
        proof=z.SolverFor('QF_NRA')
        proof.add(den>=2**42,den<=2**64-1,paid>=0,paid<=den,m>=1,
                  den*m+rem==2**64-1,rem>=0,rem<=den-1,
                  z.Or(den*m<2**63,den*m>=2**64,paid*m>den*m,paid*m<0))
        check(proof.check()==z.unsat,'invalid pair normalization bounds')
        expect(46,(183,2,0,-1),(63,2,0,0),(47,32,0,0),(47,41,0,0))
    else:
        expect(46,(53,2,25,1<<21))
    for top in ([63] if scaled else range(42,64)):
        r=wide.copy()
        run(44,46,r)
        same(r[2],z.LShR(d,42))
        if scaled:
            run(46,50,r)
        elif top<63:
            pos=top
            for j,n in enumerate((16,8,4,2,1)):
                i=47+5*j
                run(i,i+2,r)
                same(r[2],z.LShR(r[0],64-n))
                expect(i+2,(85,2,2,0))
                if pos+n<=63:
                    run(i+3,i+5,r)
                    pos+=n
        run(72,79,r)
        scale=z.UDiv(z.BitVecVal(-1,64),d) if scaled else 1<<(63-top)
        D=d*scale if scaled else d<<(63-top)
        mask=(1<<32)-1
        for k,v in {0:D-(D&mask),3:z.LShR(D,32),4:D&mask,5:mask,
                    6:x,7:d-y,9:a*scale if scaled else a<<(63-top)}.items():same(r[k],v)
    expect(79,(133,16,0,6),(123,33,104,0),(191,118,0,0),
           (133,16,0,3),(123,33,112,0),*done)

    # Local-call ABI restores r6..r9. Both calls preserve divisor components.
    A,H,L=z.BitVecs('normalized high low',64)
    fixed={0:H<<32,3:H,4:L,5:z.BitVecVal(mask,64)}
    r=dict(fixed)
    r.update({6:x,9:A})
    run(86,113,r)
    high=lambda v:z.LShR(v,32)
    t=high((A&mask)*(x&mask))+(x&mask)*high(A)
    u=(A&mask)*high(x)+(t&mask)
    same(r[8],high(t)+high(u)+high(A)*high(x))
    same(r[7],high(A*x))
    same(r[6],(A*x)&mask)
    for k,v in fixed.items():same(r[k],v)
    for i,j in [(113,7),(132,6)]:
        R,T,Q=z.BitVecs('remainder digit prefix',64)
        r=dict(fixed)
        r.update({6:T,7:T if j==7 else Q,8:R})
        run(i,i+7,r)
        same(r[2],z.UDiv(R,H))
        same(r[8],(z.URem(R,H)<<32)+T)
        same(r[9],z.UDiv(R,H)*L)
        for k,v in fixed.items():same(r[k],v)
        same(r[6],T)
        if j==6:same(r[7],Q)
        # exact / carry / one / two corrections, proved by refinement.arithmetic
        dec=[(23,2,0,1),(31,73,0,0),(15,8,0,0)]
        expect(i+7,(61,152,8,0),*dec,(173,8,4,0),(61,152,3,0),*dec)
    expect(129,(31,152,0,0),(191,39,0,0),(103,7,0,32))
    expect(148,(15,114,0,0),(149,0,0,0))
    return start
