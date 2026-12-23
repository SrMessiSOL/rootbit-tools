"""Size-oriented lowering for the verified 3.8 financial image."""
from hashlib import sha256
from .language import check
from .ratio import call
from .sbpf import Assembler, elf
from .vault38 import validate


def fee_split(c, src, dst, suffix):
    # Above 10M, floor((n-10M)/10)+2.5M = floor(n/10)+1.5M.
    c.mov(dst,src)
    c.branch('<=',dst,10000000,'low_'+suffix)
    c.alu('/',dst,10)
    c.alu('+',dst,1500000)
    c.jump('end_'+suffix)
    c.mark('low_'+suffix)
    c.alu('/',dst,2)
    c.branch('<=',dst,2500000,'end_'+suffix)
    c.const(dst,2500000)
    c.mark('end_'+suffix)


def lower(a, *, inline_fees=False, affine=False, single=False, zero_power=False, direct_power=False):
    check(sha256(elf(a.encode_linked()[0])).hexdigest() ==
          'adbcc9a99f268d5729c836012c919f541703b5289dacf9cd4cb4ab2512109267',
          'unsupported finance39 layout')
    out = Assembler()
    pos = {}
    for pc, ins in enumerate(a.insns):
        pos[pc] = len(out.insns)
        if direct_power:
            # Only one call site in the pinned image. r4 holds the exponent
            # and is untouched until the callee consumes it.
            if pc == 182:
                check(ins[:3] == (0xbf,3,4), 'unexpected power argument')
                continue
            if pc == 595:
                check(ins[:3] == (0xbf,8,3), 'unexpected power entry')
                out.mov(8,4)
                continue
        if zero_power and pc == 177:
            # k=0 gives exactly 10^18 before rescaling. r3 still holds b.
            out.branch("==",4,0,"L57")
        if single and 663 <= pc <= 667:
            # After the overflow guard hi < denominator. A zero upper
            # limb allows native division for both rounding modes.
            if pc == 663:
                out.branch('==',2,0,'native40')
                out.insns.append(ins)
                out.branch('<',2,9,'bounded_short',reg=True)
                out.jump('wide37')
                out.mark('native40')
                out.insns.extend(a.insns[666:668])
            continue
        if inline_fees and affine and (213 <= pc <= 221 or 345 <= pc <= 353):
            if pc == 213:
                fee_split(out,0,9,'schedule')
            elif pc == 345:
                fee_split(out,5,4,'swap')
            continue
        if inline_fees and (213 <= pc <= 221 or pc == 225 or 345 <= pc <= 353):
            out.insns.append(ins)
        elif pc == 73:
            # Both claim numerators have factor a <= b. Neither quotient
            # overflows. The ratio routine normalizes its own denominator.
            out.mov(2, 9)
            out.mov(3, 6)
            out.mov(4, 0)
            out.const(5, 0)
            call(out, 'ratio')
            out.store(1, 104, 0)
            out.mov(2, 9)
            out.load(4, 1, 10416)
            out.mov(3, 4)
            out.alu('-', 3, 8, reg=True)
        elif 74 <= pc <= 88:
            continue
        elif pc == 90:
            out.jump('amount39')
        elif pc == 91:
            continue
        elif pc == 155:
            # Linear schedule c*e <= b without a potentially overflowing product.
            out.branch('==', 8, 0, 'L50')
            out.mov(2, 0)
            out.alu('/', 2, 8, reg=True)
            out.branch('>', 7, 2, 'error_1', reg=True)
        elif 156 <= pc <= 161:
            continue
        elif pc == 213:
            out.mov(5, 0)
            call(out, 'split39')
        elif 214 <= pc <= 221:
            continue
        elif pc == 225:
            out.store(1, 128, 4)
        elif pc == 317:
            # Reuse the zeroing tail directly on a false wallet flag.
            out.branch('>', 7, 9, 'clear37_120', reg=True)
        elif pc == 318:
            continue
        elif pc == 345:
            call(out, 'split39')
        elif 346 <= pc <= 353:
            continue
        elif pc == 401:
            out.mov(0, 2)
            out.jump('reserves39')
        elif pc in (402, 403, 431, 432):
            continue
        elif pc == 438:
            # Both lower bounds follow from the minimum budget.
            out.branch('<', 0, 10000000, 'error_1')
            out.insns.append(ins)
        elif 473 <= pc <= 475:
            # spend rises by 1..3 per increment. The initial estimate
            # overshoots by at most 2, so the remaining cash is in [0,2].
            continue
        elif pc == 753:
            # Sum the two rounded fees before adding the base.
            out.mov(2, 8)
            out.alu('*', 2, 195)
            out.alu('+', 2, 9999)
            out.alu('/', 2, 10000)
            out.alu('+', 2, 8, reg=True)
        elif 754 <= pc <= 758:
            continue
        elif pc == 759:
            # r8 is restored by the local return.
            out.alu('*', 8, 30)
            out.alu('+', 8, 9999)
            out.alu('/', 8, 10000)
            out.alu('+', 2, 8, reg=True)
        elif 760 <= pc <= 763:
            continue
        else:
            out.insns.append(ins)
    out.labels.update({n: pos[i] for n, i in a.labels.items()})
    out.repeat_bounds = {pos[i]: v for i, v in a.repeat_bounds.items()}
    out.labels.update(amount39=pos[429], reserves39=pos[412])
    if not inline_fees and affine:
        out.mark('split39')
        fee_split(out,5,4,'shared')
        out.emit(0x95,text='exit')
    elif not inline_fees:
        out.mark('split39')
        out.insns.extend(a.insns[345:347])
        out.branch('<=', 4, 2500000, 'extra39')
        out.const(4, 2500000)
        out.mark('extra39')
        out.branch('<=', 5, 10000000, 'return39')
        out.insns.extend(a.insns[350:354])
        out.mark('return39')
        out.emit(0x95, text='exit')
    for i, (op, d, s, off, k, t) in enumerate(out.insns):
        if op == 133 and s == 1:
            out.insns[i] = op, d, s, off, out.labels[t.split()[1]]-i-1, t
    validate(elf(out.encode_linked()[0]))
    return out
