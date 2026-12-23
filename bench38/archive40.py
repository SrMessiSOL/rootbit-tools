"""Recompute historical CU totals from pinned data without running any participant."""
import csv
import json
import sys
from hashlib import sha256
from pathlib import Path
from .holdout40 import audit
from .shared39 import require


def verify(folder):
    reports = Path(__file__).resolve().parents[1]/'reports'
    directory = reports/'4.0-dev6'
    baseline = audit(directory, reports/'4.0-dev5')
    results = json.loads((directory/'results.json').read_bytes())
    pins = {r['sha256']: r for r in results['results']}
    sums = {r['name']: [0]*14 for r in pins.values()}
    require(len(sums)==12)
    for seed,expected in results['inputs'].items():
        data = (folder/seed/'full.csv').read_bytes()
        require(sha256(data).hexdigest()==expected and len(data.splitlines())==140000)
    labels = {}
    for line in (directory/'receipts.txt').read_text().splitlines():
        seed,tag,pin,expected = line.split()
        require(tag.isalnum() and labels.setdefault(tag,pin)==pin)
        trace = (folder/seed/(tag+'.csv')).read_bytes()
        require(sha256(trace).hexdigest()==expected)
        header,*rows = trace.splitlines()
        require(header==b'impl,group,operation,case,cu,bytes' and len(rows)==140000)
        totals = sums[pins[pin]['name']]
        size = pins[pin]['bytes']
        # The shared replay driver emits a generic impl label. Bind identity
        # via the reviewed receipt, trace hash and size instead.
        for i,row in enumerate(rows):
            _,group,op,index,cu,n = row.split(b',')
            require(group==b'full' and int(op)==i//10000+1 and int(index)==i%10000)
            cost = int(cu)
            require(cost>0 and int(n)==size)
            totals[i//10000] += cost
    require(len(labels)==12)
    with (directory/'operations.csv').open() as handle:
        operations = list(csv.DictReader(handle))
    require(len(operations)==14)
    for name,values in sums.items():
        require(all(v/100000==float(row[name]) for v,row in zip(values,operations)))
    return dict(historical_elf=baseline, tags=labels, traces=120,
                rows=120*140000, operation_cu_totals=sums)


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
