"""Lower terminal floor(a*x/d), floor(a*(d-y)/d) after unsigned bounds checks."""
from .sbpf import Assembler


def match(code, pc):
    """Recognize an exact post-allocation block, independent of names and opcode."""
    block=code[pc:pc+28]
    if len(block)!=28:
        return
    if block[0][0]!=0xb5 or any(block[i][:3]!=(0x7b,1,2) or type(block[i][3]) is not int for i in (14,25)):
        return
    err=block[0][3]
    saved,base=block[3][3],block[4][3]
    first,second=block[14][3],block[25][3]
    if err!='error_1' or saved==base or not all(isinstance(n,int) and n<0 and n%8==0 for n in (saved,base)):
        return
    a=Assembler()
    a.branch('<=',0,0,err)
    a.branch('>',9,0,err,reg=True)
    a.branch('>',8,0,err,reg=True)
    a.store(10,saved,0)
    a.store(10,base,1)
    for index,offset in enumerate((first,second)):
        if index:
            a.mov(3,0)
            a.branch('<',0,8,err,reg=True)
            a.alu('-',3,8,reg=True)
        a.mov(2,9)
        if not index:
            a.mov(3,6)
        a.mov(4,0)
        a.const(5,0)
        a.emit(0x85,src=1,text='local ratio')
        a.branch('!=',5,0,err)
        a.mov(2,0)
        if not index:
            a.load(0,10,saved)
        a.load(1,10,base)
        a.store(1,offset,2)
    a.finish(0)
    if len(a.insns)==len(block) and all(u[:5]==v[:5] and (u[0]!=0x85 or u[5]==v[5]) for u,v in zip(block,a.insns)):
        return first,second


def emit_pair(c, first, second, scale=False):
    # Entry: r0=d>0, r9=a<=d, r6=x, r8=y<=d, r1=account base.
    def op(symbol,d,s):
        c.alu(symbol,d,s,reg=True)

    def shift(r,bits):
        c.emit(0x67 if bits>0 else 0x77,r,imm=abs(bits),
               text=f"r{r} {'<<' if bits>0 else '>>'}= {abs(bits)}")

    wide=c.label()
    c.mov(2,0)
    shift(2,-42)
    c.branch('!=',2,0,wide)
    # a = H*B + L, B=2^21. For z<d, H*z and L*z are <2^63.
    # Divide H*z first. Carry only its remainder into the next digit.
    c.mov(3,9)
    shift(3,-21)
    c.mov(4,9)
    c.alu('&',4,(1<<21)-1)

    def fractional(z):
        c.mov(5,3)
        op('*',5,z)
        c.mov(7,5)
        op('/',7,0)
        shift(7,21)
        op('%',5,0)
        shift(5,21)
        op('*',z,4)
        op('+',z,5)
        op('/',z,0)
        op('+',7,z)

    c.mov(2,6)
    op('/',2,0)
    op('*',2,9)
    op('%',6,0)
    fractional(6)
    op('+',7,2)
    c.store(1,first,7)
    c.mov(2,0)
    op('-',2,8)
    refund=c.label()
    c.branch('!=',2,0,refund)
    c.store(1,second,2)
    c.finish(0)
    c.mark(refund)
    fractional(2)  # z=d is safe too, since d < B^2
    c.store(1,second,7)
    c.finish(0)

    c.mark(wide)
    c.mov(7,0)
    op('-',7,8)
    # r2 still contains the top 22 bits of d.
    if scale:
        # q = floor(MAX/d). For a <= d, both a*q and d*q fit a word.
        # If q >= 1 then (q+1)*d > MAX, so q*d has bit 63 set.
        c.const(2,-1)
        op('/',2,0)
        op('*',0,2)
        op('*',9,2)
    else:
        ready=c.label()
        c.branch('>=',2,1<<21,ready)
        for bits in (16,8,4,2,1):
            skip=c.label()
            c.mov(2,0)
            shift(2,bits-64)
            c.branch('!=',2,0,skip)
            shift(0,bits)
            shift(9,bits)
            c.mark(skip)
        c.mark(ready)
    c.const(5,-1)
    shift(5,-32)
    c.mov(3,0)
    shift(3,-32)
    c.mov(4,0)
    op('&',4,5)
    op('-',0,4)  # aligned high half of normalized divisor
    # A forward local call preserves x and the normalized factor (r6-r9).
    # The digit routine also leaves r0, r1 and r3-r5 unchanged.
    helper=c.label()
    c.emit(0x85,src=1,text='local '+helper)
    c.store(1,first,2)
    c.mov(6,7)
    c.emit(0x85,src=1,text='local '+helper)
    c.store(1,second,2)
    c.finish(0)
    c.mark(helper)
    c.mov(2,9)
    op('*',2,6)
    c.store(10,-8,2)
    # Compute the upper word by summing two cross terms with carries.
    c.mov(2,6)
    op('&',2,5)
    c.mov(7,9)
    op('&',7,5)
    c.mov(8,7)
    op('*',8,2)
    shift(8,-32)
    shift(9,-32)
    op('*',2,9)
    op('+',8,2)
    c.mov(2,8)
    op('&',2,5)
    shift(8,-32)
    shift(6,-32)
    op('*',7,6)
    op('+',7,2)
    shift(7,-32)
    op('+',8,7)
    op('*',9,6)
    op('+',8,9)
    c.load(6,10,-8)
    c.mov(7,6)
    shift(7,-32)
    op('&',6,5)
    # Two quotient digits, each estimate at most two too large.
    for digit in (7,6):
        c.mov(2,8)
        op('/',2,3)
        op('%',8,3)
        shift(8,32)
        op('+',8,digit)
        c.mov(9,2)
        op('*',9,4)
        exact=c.label()
        for correction in range(2):
            c.branch('>=',8,9,exact,reg=True)
            c.alu('-',2,1)
            op('-',9,4)
            op('+',8,0)
            if not correction:
                c.branch('<',8,0,exact,reg=True)
        c.mark(exact)
        if digit==7:
            op('-',8,9)
            c.mov(7,2)
            shift(7,32)
    op('+',2,7)
    c.emit(0x95,text='exit')


def optimize(c):
    for pc in reversed(range(len(c.insns)-27)):
        if c.insns[pc][0]!=0xb5:
            continue
        outputs=match(c.insns,pc)
        if not outputs or any(pc<j<pc+28 for j in c.labels.values()):
            continue
        start,end=pc+3,pc+28
        part=Assembler()
        part.unique=c.unique
        emit_pair(part,*outputs,scale=getattr(c,'range_opt',False))
        c.unique=part.unique
        diff=len(part.insns)-(end-start)
        c.insns[start:end]=part.insns
        c.labels={k:v+diff if v>=end else v for k,v in c.labels.items()}
        c.labels.update({k:start+v for k,v in part.labels.items()})
        c.sections=[(k,v+diff if v>=end else min(v,start)) for k,v in c.sections]
        c.peak=max(c.peak,8)
