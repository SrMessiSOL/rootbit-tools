"""Available combinations of paired and division policies."""
from itertools import product

BASE = ('compact','split','speed')
PAIRED = tuple(policy + backend for policy,backend in
               product(('paired','scaled'), ('','-inline','-shift','-radix')))


ALL = BASE + PAIRED + ('paired-fast',)

# Bits toggle fee inlining, common scaling, short/long zero exits,
# affine fee splitting and immediate single-word division.
SEARCH = tuple(f'grid-{mask:02x}' for mask in range(64))


def policy(name):
    if name == "grid-15p":
        return 0x15
    return int(name[5:],16) if name in SEARCH else 0
