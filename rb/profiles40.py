"""Available combinations of paired and division policies."""
from itertools import product

BASE = ('compact','split','speed')
PAIRED = tuple(policy + backend for policy,backend in
               product(('paired','scaled'), ('','-inline','-shift','-radix')))


ALL = BASE + PAIRED + ('paired-fast',)

# Bits toggle fee inlining, common scaling, short/long zero exits,
# affine fee splitting and immediate single-word division.
# Bit 6 skips zero periods. Bit 7 uses in-place complements and passes
# the power exponent in its existing register.
SEARCH = tuple(f'grid-{mask:02x}' for mask in range(256))


def policy(name):
    if name == "balanced-bands40":
        return 0xd7 | 1024 | 2048 | 4096
    if name == "bands40":
        return 0xd7 | 1024 | 2048
    if name == "reuse40":
        return 0xd7 | 1024
    if name == "claim-only40":
        return 0xd7 | 512  # Guard scaling with the operation selector.
    if name == "claim40":
        return 0xd7
    if name in ('grid-d5w','range40','flow40','native40','blocks40','compact44'):
        return 0x1d5
    if name == "grid-15p":
        return 0x15
    return int(name[5:],16) if name in SEARCH else 0
