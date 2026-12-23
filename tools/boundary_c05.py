"""Measure mixed-width paired ratios independently of the historical fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from routes_c04 import oracle, program


def run(runner, images):
    top = 2**64-1
    rows = []
    for op in (2, 6):
        for width in (42, 43, 46, 47, 48, 49, 63):
            for delta in (-1, 0, 1):
                d = 2**width + delta
                for a in (1, d//2, d-1, d):
                    for b in (0, 2**48-1, top):
                        args = [a,d,0,b] if op == 2 else [a,b,b,d]
                        rows.append([op,*args,0,0,0,0,0])
    source = program()
    expected = [oracle(source,row) for row in rows]
    payload = ''.join(' '.join(map(str,row))+'\n' for row in rows).encode()
    report = dict(inputs=sha256(payload).hexdigest(),cases=len(rows),results={})
    baseline = None
    for image in images:
        raw = subprocess.check_output([runner,image,'--cu'],input=payload,timeout=120)
        traces = [list(map(int,line.split())) for line in raw.splitlines()]
        if [r[1:] for r in traces] != expected:
            raise ValueError('boundary state mismatch')
        costs = [r[0] for r in traces]
        if baseline is None:
            baseline = costs
        delta = [b-a for a,b in zip(baseline,costs,strict=True)]
        j = delta.index(max(delta))
        report['results'][sha256(image.read_bytes()).hexdigest()] = dict(
            trace=sha256(raw).hexdigest(), improved=sum(v<0 for v in delta),
            worse=sum(v>0 for v in delta), max_delta=delta[j],
            case=rows[j], cu=[baseline[j],costs[j]])
    return report


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]),list(map(Path,sys.argv[2:]))),indent=2))
