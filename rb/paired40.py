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
        c.const(2,-1)
        c.alu('/',2,0,reg=True)
        c.alu('*',0,2,reg=True)
        c.alu('*',9,2,reg=True)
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
