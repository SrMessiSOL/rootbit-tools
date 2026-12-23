"""Pick a non-dominated ELF using only a dedicated, pinned training corpus."""
from pathlib import Path
from hashlib import sha256
import csv
import json
import sys
from rb.profiles40 import BASE, ALL
from .shared39 import CORPUS, SEED, require


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def select(directory, budget, names=BASE):
    require(digest(directory/SEED/'full.csv') == CORPUS)
    profiles = []
    for name in names:
        artifact = directory.parent/(name+'.40.so')
        measurement = directory/(name+'.csv')
        size = artifact.stat().st_size
        require((directory/(name+'.log')).read_text().split() ==
                [SEED, 'rootbit', digest(artifact), digest(measurement)])
        values = []
        with measurement.open() as f:
            reader = csv.reader(f)
            require(next(reader) == ['impl','group','operation','case','cu','bytes'])
            for i, (tag, group, op, case, cu, length) in enumerate(reader):
                require((tag,group,int(op),int(case)) == ('rootbit','full',i//10000+1,i%10000))
                require(int(cu)>0 and int(length)==size)
                values.append(int(cu))
        require(len(values)==140000)
        profiles.append(dict(profile=name, bytes=size, mean=sum(values)/len(values),
                             p95=sorted(values)[132999], maximum=max(values),
                             sha256=digest(artifact), csv=digest(measurement)))
    metrics = ('mean','p95','maximum','bytes')
    def dominates(a,b):
        return all(a[k]<=b[k] for k in metrics) and any(a[k]<b[k] for k in metrics)
    frontier = [p for p in profiles if not any(dominates(q,p) for q in profiles)]
    feasible = [p for p in frontier if p['bytes'] <= budget]
    if not feasible:
        raise ValueError('no verified training candidate fits the requested budget')
    best = min(feasible,key=lambda p:tuple(p[k] for k in metrics))
    return dict(training_seed=SEED, budget=budget, profiles=profiles,
                frontier=[p['profile'] for p in frontier], selected=best['profile'])


if __name__ == '__main__':
    names = ALL if sys.argv[3:] == ['--all'] else BASE
    require(sys.argv[3:] in ([],['--all']))
    print(json.dumps(select(Path(sys.argv[1]),int(sys.argv[2]),names),indent=2))
