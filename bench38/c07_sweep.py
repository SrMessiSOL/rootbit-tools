"""Validate a paired sweep of synthetic authorities, kept separate from throughput."""
from pathlib import Path
import csv
import sys
from .cpi40 import CASES
from .shared39 import require


def sweep(path):
    rows = {}
    bumps = {}
    with path.open() as stream:
        for seed,bump,name,n,total,peak,rejected in csv.reader(stream):
            seed,bump,n,total,peak,rejected = map(int,(seed,bump,n,total,peak,rejected))
            require(1<=seed<=32 and 0<=bump<=255 and name in CASES)
            require(bumps.setdefault(seed,bump)==bump)
            require((seed,name) not in rows)
            require(n==32 and rejected==2 and 0<peak<=total<=peak*n)
            rows[seed,name] = bump,total
    require(len(rows)==32*len(CASES))
    return rows


def summarize(folder,stream):
    root,c = [sweep(folder/(side+'-sweep.csv')) for side in ('root','c')]
    writer = csv.writer(stream,lineterminator='\n')
    writer.writerow(['operation','authorities','rootbit_mean','c_mean','min_c_minus_rootbit',
                     'max_c_minus_rootbit','rootbit_lower','ties','c_lower'])
    for name in CASES:
        costs = []
        for seed in range(1,33):
            bump,a = root[seed,name]
            other,b = c[seed,name]
            require(bump==other)
            costs.append((a,b))
        delta = [(b-a)/32 for a,b in costs]
        writer.writerow([name,len(costs),*[sum(col)/1024 for col in zip(*costs)],
                         min(delta),max(delta),sum(v>0 for v in delta),
                         delta.count(0),sum(v<0 for v in delta)])


if __name__=='__main__':
    summarize(Path(sys.argv[1]),sys.stdout)
