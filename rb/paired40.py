"""Shared paired ratios for Claim and Remove Liquidity in the pinned finance suite."""
from .ratio import call
from .language import check


def pair(c, normalize, mask=0):
    # Claim: denominator b, multiplier a, numerators d and b-c.
    c.branch('==',0,0,'error_1')
    c.branch('>',9,0,'error_1',reg=True)
    c.branch('>',8,0,'error_1',reg=True)
    if mask & 128:
        # Modular negation plus b yields b-c exactly after the c <= b guard.
        c.emit(0x87,8,text='neg r8')
        c.alu('+',8,0,reg=True)
    else:
        c.mov(2,0)
        c.alu('-',2,8,reg=True)
        c.mov(8,2)
    c.const(7,0)
    c.jump('pair40')
    c.mark('withdraw40')
    c.branch('!=',4,6,'other57')
    c.branch('==',9,0,'error_1')
    c.branch('>',9,6,'error_1',reg=True)
    c.mov(6,0)
    c.load(0,1,10432)

    # Both arms establish 0 <= a <= D, D > 0. Thus both quotients fit.
    c.mark('pair40')
    reuse = bool(mask & 1024)
    if reuse:
        check(normalize,'reused scale needs normalization')
        from .scale40 import MID, reciprocal
        reciprocal(c,0,2,'long40')
    else:
        c.mov(2,0)
        c.emit(0x77,2,imm=42,text='r2 >>= 42')
        c.branch('!=',2,0,'long40')
    c.mov(3,9)
    c.emit(0x77,3,imm=21,text='r3 >>= 21')
    c.mov(4,9)
    c.alu('&',4,2097151)
    call(c,'shortFloor37')
    c.store(1,104,5)
    c.branch('<',5,7,'error_1',reg=True)
    if mask & 256:
        # Defer zero initialization until the exceptional path.
        c.branch('==',8,0,'zeroSecond40')
    elif mask & 4:
        # A zero second numerator still has to meet the withdrawal minimum.
        c.const(5,0)
        c.branch('==',8,0,'minimum40')
    c.mov(6,8)
    call(c,'shortFloor37')
    c.jump('minimum40')

    if mask & 256:
        c.mark('zeroSecond40')
        c.const(5,0)
        c.jump('minimum40')
    c.mark('long40')
    if normalize:
        if mask & 512:
            # r4 still holds the original selector on the long edge.
            c.branch("==",4,6,"unscaledWithdraw40")
        # Scale once for both products. a*scale <= D*scale <= MAX.
        if reuse:
            c.branch('==',2,1,'scaleDone40')
            if mask & 2048:
                c.branch('>=',2,MID,'scaleDone40')
        else:
            c.const(2,-1)
            c.alu('/',2,0,reg=True)
        c.alu('*',0,2,reg=True)
        c.alu('*',9,2,reg=True)
        if reuse:
            c.mark('scaleDone40')
        if mask & 512:
            c.mark('unscaledWithdraw40')
    c.mov(2,9)
    c.mov(3,6)
    c.mov(6,0)
    c.mov(4,0)
    c.const(5,0)
    call(c,'ratio')
    c.store(1,104,0)
    c.branch('<',0,7,'error_1',reg=True)
    if mask & 8:
        # ratio returns r5 == 0 on a successful floor quotient.
        c.branch('==',8,0,'minimum40')
    c.mov(2,9)
    c.mov(3,8)
    c.mov(4,6)
    call(c,'ratio')
    c.mov(5,0)
    c.mark('minimum40')
    c.load(2,1,10400)
    c.branch('==',2,2,'commit40')
    c.load(2,1,10448)
    c.branch('<',5,2,'error_1',reg=True)
    c.mark('commit40')
    c.store(1,112,5)
    c.jump('clear37_120')


def patches(a, normalize, mask=0):
    # Discover the Claim entry from the selector guard rather than a PC.
    joins = [name for name,i in a.labels.items() if i and
             a.insns[i-1][:4] == (0x15,4,0,'error_1') and
             a.insns[i-1][4] == 0 and i < a.labels['withdraw37']]
    check(len(joins)==1,'ambiguous claim entry')
    return [(joins[0],'other57',lambda c:pair(c,normalize,mask)),
            ('large6','purchase37',lambda c:None)]


def shift_normalize(c):
    """Entry has 2^22 <= d < 2^63 and hi < d. Shift until d's top bit is set."""
    c.mark('shift40')
    c.alu('+',2,2,reg=True)
    c.emit(0x75,0,off='noCarry40',text='if signed r0 >= 0 goto noCarry40')
    c.alu('+',2,1)
    c.mark('noCarry40')
    c.alu('+',0,0,reg=True)
    c.alu('+',4,4,reg=True)
    c.repeat_bounds[len(c.insns)] = 41
    c.emit(0x65,4,off='shift40',text='if signed r4 > 0 goto shift40')


def radix22(c):
    """Two digits when D < 2^42 and the high limb is below 2^22."""
    c.branch('>=',2,4,'bad_ratio',reg=True)
    c.branch('!=',2,0,'nonzero22')
    c.alu('/',0,4,reg=True)
    c.emit(0x95,text='exit')
    c.mark('nonzero22')
    c.emit(0xc5,4,off='ready37',text='if signed r4 < 0 goto ready37')
    c.branch('>=',2,1<<22,'wide37')
    c.mov(3,4)
    c.emit(0x77,3,imm=42,text='r3 >>= 42')
    c.branch('!=',3,0,'wide37')
    c.emit(0x67,2,imm=42,text='r2 <<= 42')
    c.mov(3,0)
    c.emit(0x77,3,imm=22,text='r3 >>= 22')
    c.alu('+',2,3,reg=True)
    c.mov(6,2)
    c.alu('/',6,4,reg=True)
    c.alu('%',2,4,reg=True)
    c.emit(0x67,2,imm=22,text='r2 <<= 22')
    c.alu('&',0,(1<<22)-1)
    c.alu('+',0,2,reg=True)
    c.alu('/',0,4,reg=True)
    c.emit(0x67,6,imm=22,text='r6 <<= 22')
    c.alu('+',0,6,reg=True)
    c.emit(0x95,text='exit')


def prioritize(a):
    # After vault and op>7, partition the remaining unsigned domain 0..7.
    start=29
    check(a.insns[start-1][:3]==(37,4,0) and a.insns[start-1][4]==7, 'selector partition')
    old=a.insns[start:start+4]
    check([(x[0],x[1],x[4]) for x in old]==[(37,4,4),(37,4,2),(21,4,1),(21,4,0)],'selector layout')
    w=a.labels['withdraw40']
    wallet=a.labels[old[2][3]]
    swap=a.labels[old[1][3]]
    check(w==40 and a.insns[w][:5]==(85,4,0,'other57',6) and
          w<wallet<swap and a.insns[wallet-1][0]==a.insns[swap-1][0]==5,
          'terminal layout')
    order=(list(range(start))+[None]*5+list(range(wallet,swap))+list(range(start+4,w))
           +list(range(w+1,wallet))+list(range(swap,len(a.insns))))
    pos={v:k for k,v in enumerate(order) if v is not None}
    pos[w]=pos[w+1]
    pos[len(a.insns)]=len(order)
    a.labels={name:pos[j] for name,j in a.labels.items()}
    a.repeat_bounds={pos[j]:n for j,n in a.repeat_bounds.items()}
    a.labels['claimEntry40']=pos[start+4]
    from .sbpf import Assembler
    dispatch=Assembler()
    for op,k,name in [('==',6,'withdraw40'),('==',2,'claimEntry40'),('>',4,'other57'),
                      ('>',2,old[1][3]),('==',0,'error_1')]:
        dispatch.branch(op,4,k,name)
    a.insns=[a.insns[j] if j is not None else dispatch.insns[i-start] for i,j in enumerate(order)]
    a.insns[start-1],a.insns[start]=a.insns[start],a.insns[start-1]
