"""Available combinations of paired and division policies."""
from itertools import product

BASE = ('compact','split','speed')
PAIRED = tuple(policy + backend for policy,backend in
               product(('paired','scaled'), ('','-inline','-shift','-radix')))


ALL = BASE + PAIRED + ('paired-fast',)
