"""Offline counterfactual only. Never write the experimental ELF to a release directory."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import z3 as z
from compare_c05 import compare
from routes_c04 import replay, ROOT


def candidate(split):
    receipt=json.loads((ROOT/'reports/c05/paired.json').read_text())
    if hashlib.sha256(split).hexdigest()!=receipt['elfs'][1]:
        raise ValueError('unexpected split profile')
    pos=120+60*8
    if struct.unpack_from('<BBhi',split,pos)!=(21,4,4,6):
        raise ValueError('expected selector guard')
    d=z.Int('unsigned_divisor')
    solver=z.Solver()
    solver.set(timeout=5000)
    solver.add(d>=2**63,d<2**64,(2**64-1)/d!=1)
    if solver.check()!=z.unsat:
        raise ValueError('identity unproved')
    # JSLT r0, 0 selects unsigned divisors >= 2^63. Both operations
    # reach slot 60 with the divisor in r0. Slot 64 overwrites r2.
    return split[:pos]+struct.pack('<BBhi',197,0,4,0)+split[pos+8:]


def run(runner,base,split):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'identity.so'
        path.write_bytes(candidate(Path(split).read_bytes()))
        control=json.loads((ROOT/'reports/c04/routes.json').read_text())
        result=replay(runner,path)
        if result != dict(control,elf=result['elf']):
            raise ValueError('state mismatch')
        return dict(routes=result,paired=compare(runner,base,path),
                    holdout=compare(runner,base,path,seed=40502))


if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))
