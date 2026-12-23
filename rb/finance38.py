"""Compact paired quotients on the exact balanced financial kernel."""
from hashlib import sha256
from .language import check
from .ratio import call
from .sbpf import Assembler, elf

BASE = 'ce53d9e028c673025baba59988d6133ee80a926ad2aafdd2f33e4b4e348e2f69'


def compact(a):
    check(sha256(elf(a.encode_linked()[0])).hexdigest() == BASE,
          'unsupported finance38 layout')
    out = Assembler()
    positions = {}
    for pc, ins in enumerate(a.insns):
        positions[pc] = len(out.insns)
        if pc == 46:
            # b-c <= b < 2^42. Both 21-bit partial products fit, even
            # when c is zero. Reuse the leaf after the whole-limb step.
            out.mov(6,0)
            out.alu('-',6,8,reg=True)
            out.const(2,0)
            call(out,'claim_fraction38')
            out.store(1,112,5)
        elif 47 <= pc <= 59:
            continue
        elif pc == 783:
            out.mark('claim_fraction38')
            out.insns.append(ins)
        elif 424 <= pc <= 428:
            # The ratio helper also normalizes unscaled 128-bit products.
            continue
        else:
            out.insns.append(ins)
    out.labels.update({name:positions[pc] for name,pc in a.labels.items()})
    out.repeat_bounds = {positions[k]:v for k,v in a.repeat_bounds.items()}
    for i,(op,d,s,off,k,t) in enumerate(out.insns):
        if op == 133 and s == 1:
            out.insns[i] = op,d,s,off,out.labels[t.split()[1]]-i-1,t
    from .vault38 import validate
    validate(elf(out.encode_linked()[0]))
    return out
