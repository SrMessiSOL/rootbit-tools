"""Named-block lowering for the unsigned quotient in the finance backend."""
from .sbpf import Assembler, elf
from .language import check
from .profiles40 import BASE, PAIRED, SEARCH, policy
from .ratio import call
from .vault38 import validate


def replace_blocks(a, patches):
    """Relocate labels, local calls and bounded back edges after block replacement."""
    out = Assembler()
    positions = {}
    spans = sorted((a.labels[start], a.labels[end], emit)
                   for start, end, emit in patches)
    keep = 0
    for start, end, emit in spans:
        check(keep <= start < end, 'overlapping block rewrite')
        for index in range(keep, start):
            positions[index] = len(out.insns)
            out.insns.append(a.insns[index])
        positions[start] = len(out.insns)
        emit(out)
        keep = end
    for index in range(keep, len(a.insns)):
        positions[index] = len(out.insns)
        out.insns.append(a.insns[index])
    for name, index in a.labels.items():
        if index in positions:
            check(name not in out.labels, 'duplicate relocated label')
            out.labels[name] = positions[index]
    for index, bound in a.repeat_bounds.items():
        if index in positions:
            out.repeat_bounds[positions[index]] = bound
    return out


def route(c, split):
    # r2:r0 is a checked dividend, r4 is nonzero and r9 = 2^32.
    c.branch('>=', 2, 4, 'bad_ratio', reg=True)
    c.branch('!=', 2, 0, 'nonzero40')
    c.alu('/', 0, 4, reg=True)
    c.emit(0x95, text='exit')
    c.mark('nonzero40')
    c.emit(0xc5, 4, off='ready37', text='if signed r4 < 0 goto ready37')
    c.branch('>=', 4, 9, 'wide37', reg=True)
    # hi < d < 2^32, so the next digit always fits in a register.
    c.alu('*', 2, 9, reg=True)
    c.mov(3, 0)
    c.alu('/', 3, 9, reg=True)
    c.alu('+', 2, 3, reg=True)
    if split:
        c.mov(6, 2)
        c.alu('/', 6, 4, reg=True)
        c.alu('%', 2, 4, reg=True)
        c.alu('*', 2, 9, reg=True)
        c.alu('%', 0, 9, reg=True)
        c.alu('+', 0, 2, reg=True)
        c.alu('/', 0, 4, reg=True)
        c.alu('*', 6, 9, reg=True)
        c.alu('+', 0, 6, reg=True)
        c.emit(0x95, text='exit')
    else:
        # Scale both operands exactly before the normalizer. The next
        # scalar multiplier is then at most 2^32 - 1.
        c.alu('*', 0, 9, reg=True)
        c.alu('*', 4, 9, reg=True)
        c.emit(0xc5, 4, off='ready37', text='if signed r4 < 0 goto ready37')


def divide(c):
    c.mov(3, 4)
    c.alu('/', 3, 9, reg=True)
    c.alu('%', 4, 9, reg=True)
    c.mov(6, 0)
    c.alu('/', 6, 9, reg=True)
    c.alu('%', 0, 9, reg=True)
    c.alu('*', 9, 3, reg=True)
    call(c, 'digit40')
    c.mov(7, 5)
    c.emit(0x67, 7, imm=32, text='r7 <<= 32')
    c.mov(6, 0)
    call(c, 'digit40')
    c.mov(0, 7)
    c.alu('+', 0, 5, reg=True)
    c.const(5, 0)
    c.emit(0x95, text='exit')


def digit(c):
    # Quotient estimate and at most two corrections for a normalized divisor.
    c.mark('digit40')
    c.mov(5, 2)
    c.alu('/', 5, 3, reg=True)
    c.alu('%', 2, 3, reg=True)
    c.emit(0x67, 2, imm=32, text='r2 <<= 32')
    c.alu('+', 2, 6, reg=True)
    c.mov(8, 5)
    c.alu('*', 8, 4, reg=True)
    c.branch('>=', 2, 8, 'fixed40', reg=True)
    for step in range(2):
        c.alu('-', 5, 1)
        c.alu('-', 8, 4, reg=True)
        c.alu('+', 2, 9, reg=True)
        if not step:
            c.branch('<', 2, 9, 'fixed40', reg=True)
            c.branch('>=', 2, 8, 'fixed40', reg=True)
    c.mark('fixed40')
    c.alu('-', 2, 8, reg=True)
    c.emit(0x95, text='exit')


def overflow_guard(a):
    # The high-limb check is the join point of the rounding branches.
    joins = [label for label,index in a.labels.items()
             if a.insns[index][:4] == (0x3d,2,4,'bad_ratio')]
    check(len(joins)==1, 'expected one quotient overflow guard')
    return joins[0]


def lower(a, profile):
    mask = policy(profile)
    ranged = profile == 'range40'
    blocks = profile in ('blocks40','claim40','claim-only40','reuse40','bands40','balanced-bands40','compact44')
    fees = profile != 'compact44'
    flow = blocks or profile in ('flow40','native40')
    native = profile == 'native40'
    if ranged or flow:
        profile = 'scaled-shift' if mask & 2 else 'paired-shift'
    if profile in SEARCH or profile in ('grid-15p','grid-d5w'):
        profile = 'scaled-shift' if mask & 2 else 'paired-shift'
    if profile == "paired-fast":
        profile = "paired-shift"
    paired = profile in PAIRED
    check(paired or profile in BASE, 'unknown finance profile')
    patches = [('ready37','bad_ratio',divide)]
    if paired:
        from .paired40 import patches as paired_patches
        if profile.endswith(('-inline','-shift','-radix')):
            patches.clear()
        if profile.endswith('-radix'):
            from .paired40 import radix22
            patches.append((overflow_guard(a),'wide37',radix22))
        if ranged:
            from .range40 import normalize
            patches.extend([(overflow_guard(a),'wide37',lambda c:route(c,True)),
                            ('wide37','ready37',normalize)])
        elif profile.endswith(('-shift','-radix')):
            from .paired40 import shift_normalize
            patches.append(('wide37','ready37',shift_normalize))
        if mask & 2048:
            from .scale40 import corrected_digits
            patches.append(("ready37","bad_ratio",corrected_digits))
        patches.extend(paired_patches(a, profile.startswith('scaled'),mask))
    elif profile != 'speed':
        patches.append((overflow_guard(a),'wide37',lambda c: route(c,profile=='split')))
    c = replace_blocks(a, patches)
    if paired:
        c.labels['withdraw37'] = c.labels['withdraw40']
    if not profile.endswith(('-inline','-shift','-radix')):
        digit(c)
    if flow:
        from .flow40 import optimize
        optimize(c)
        if blocks:
            from .blocks40 import lower as blocks_lower
            blocks_lower(c,fees)
    if mask & 2048 and not mask & 4096:
        from .paired40 import prioritize
        prioritize(c)
    if native:
        # Keep native division adjacent to the overflow guard. The old
        # high-limb and sign tests apply only when the high limb is nonzero.
        start=c.labels[overflow_guard(c)]+1
        part=c.insns[start:start+5]
        check([t[0] for t in part]==[0xc5,0x3d,0x55,0x3f,0x95],'range dispatch')
        check(not set(range(start+1,start+5)).intersection(c.labels.values()),'internal label')
        c.insns[start:start+5]=[(0x55,2,0,'classify40',0,'if r2 != 0 goto classify40'),
                                *part[3:],*part[:2]]
        c.labels['classify40']=start+3
    for i,(op,d,s,off,k,t) in enumerate(c.insns):
        if op == 133 and s == 1:
            c.insns[i] = op,d,s,off,c.labels[t.split()[1]]-i-1,t
    validate(elf(c.encode_linked()[0]))
    return c
