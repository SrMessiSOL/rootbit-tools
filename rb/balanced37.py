"""Relocate the vault tail in the pinned compact finance program."""
from hashlib import sha256
from .language import check
from .sbpf import Assembler, elf


def balance(a):
    check(sha256(elf(a.encode_linked()[0])).hexdigest() ==
          'cabe6534142f7912e505b28b8afcb37e331412b02bace5c89748c53ed5b4f4b4',
          'unsupported balanced37 layout')
    out = Assembler()
    pos = {}
    for i, ins in enumerate(a.insns):
        pos[i] = len(out.insns)
        if i == 26:
            # One status write for every operation after all account checks.
            out.insns.append(a.insns[50])
            out.branch('==',4,10,'vault37')
        elif 27 <= i <= 50:
            continue
        elif i == 216:
            out.mov(3,0)
            out.mov(8,0)
            out.load(0,1,10416)
        elif i in (217,218,226):
            continue
        elif i == 224:
            out.alu('+',3,8,reg=True)
        elif i == 225:
            out.alu('/',3,1000000000)
        elif i == 332:
            # Wallet allowance enters with the validated account count in r2.
            continue
        elif i == 351:
            out.branch('<=',7,9,ins[3],reg=True)
        elif i == 352:
            out.const(2,0)
        elif i == 545:
            out.mark('claimZero37')
            out.insns.append(a.insns[606])
            out.jump('clearLast37')
        elif i == 68:
            # The equal-input claim needs no subtraction or second quotient.
            out.branch('==',0,8,'claimZero37',reg=True)
            out.insns.append(ins)
        elif i == 70:
            continue
        elif i == 553:
            out.emit(0x45,6,off='error_1',imm=1023,text='if r6 & 1023 goto error_1')
        elif i == 554:
            continue
        elif i == 606:
            # Both subtractions are checked before sharing the three zero
            # stores and the explicit r0 success return with the other arms.
            out.mark('vault37')
            out.insns.append(a.insns[27])
            out.insns.extend(a.insns[29:45])
            out.mark('clearLast37')
        elif i == 619:
            out.emit(0x45,8,off='odd37',imm=1,text='if r8 & 1 goto odd37')
            out.jump('halve37')
        elif i in (620,621) or 722 <= i <= 735:
            # The general normalization handles scale factors 2 through 7.
            continue
        elif i == 703:
            # Only bits 16..31 feed the middle radix-2^16 digit.
            out.emit(0xbc,3,0,text='mov32 r3, r0')
        elif i == 705:
            continue
        else:
            out.insns.append(ins)
    check(not (set(a.labels) & (set(out.labels) | {'odd37','halve37'})), 'balanced label collision')
    out.labels.update({name:pos[p] for name,p in a.labels.items()})
    out.labels.update(odd37=pos[622], halve37=pos[642])
    out.repeat_bounds = {pos[k]:v for k,v in a.repeat_bounds.items()}
    for i,(op,d,s,off,k,t) in enumerate(out.insns):
        if op == 133 and s == 1:
            out.insns[i] = (op,d,s,off,out.labels[t.split()[1]]-i-1,t)
    return out
