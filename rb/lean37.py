"""Size-oriented lowering over a pinned compact37 layout."""
from hashlib import sha256
from .language import check
from .ratio import call
from .sbpf import Assembler, elf


def lower(a, *, size):
    check(sha256(elf(a.encode_linked()[0])).hexdigest() ==
          'cabe6534142f7912e505b28b8afcb37e331412b02bace5c89748c53ed5b4f4b4',
          'unsupported lean37 layout')
    out = Assembler()
    pos = {}
    for i, ins in enumerate(a.insns):
        pos[i] = len(out.insns)
        if size and i == 71:
            # r0-r8 is at most the denominator. Reuse the same quotient
            # helper, whose split factors r3 and r4 survive the first call.
            out.mov(6, 2)
            call(out, 'shortFloor37')
            out.store(1, 112, 5)
        elif size and (72 <= i <= 82 or 722 <= i <= 735):
            # The general normalization at 736 also handles factors 2..7.
            continue
        elif i == 216:
            # The post-power expression consumes only the sum of both limbs.
            out.mov(3, 0)
            out.mov(8, 0)
            out.load(0, 1, 10416)
        elif i in (217, 218, 226):
            continue
        elif i == 224:
            out.alu('+', 3, 8, reg=True)
        elif i == 225:
            out.alu('/', 3, 1000000000)
        elif i == 619:
            out.emit(0x45, 8, off='odd37', imm=1, text='if r8 & 1 goto odd37')
            out.jump('halve37')
        elif i in (620, 621):
            continue
        else:
            out.insns.append(ins)
    out.labels.update({name:pos[p] for name,p in a.labels.items()})
    out.labels.update(odd37=pos[622], halve37=pos[642])
    out.repeat_bounds = {pos[k]:v for k,v in a.repeat_bounds.items()}
    for i,(op,d,s,off,k,t) in enumerate(out.insns):
        if op == 133 and s == 1:
            out.insns[i] = (op,d,s,off,out.labels[t.split()[1]]-i-1,t)
    return out
