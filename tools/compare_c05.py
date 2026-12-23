"""Paired sampling only, with short and long denominators reported separately."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
from routes_c04 import oracle, program


def compare(runner, base, split, seed=40501):
    rng=random.Random(seed)
    cases=[]
    for op in (2,6):
        for lo,hi in ((1,2**42),(2**42,2**64)):
            for _ in range(500):
                den=rng.randrange(lo,hi)
                a=rng.randint(1,den)
                b=rng.getrandbits(64)
                c=rng.getrandbits(64)
                args=[a,den,rng.randint(0,den),b] if op==2 else [a,b,c,den]
                cases.append([op,*args,0,0,0,0,0])
    data=''.join(' '.join(map(str,row))+'\n' for row in cases).encode()
    source=program()
    expected=[oracle(source,case) for case in cases]
    costs=[]
    for image in (base,split):
        output=subprocess.check_output([runner,image,'--cu'],input=data,timeout=120)
        rows=[list(map(int,line.split())) for line in output.splitlines()]
        if [row[1:] for row in rows]!=expected:
            raise ValueError('state divergence or unexpected failure')
        costs.append([row[0] for row in rows])
    report={}
    for j,key in enumerate(('claim_short','claim_long','withdraw_short','withdraw_long')):
        a,b=[v[j*500:(j+1)*500] for v in costs]
        report[key]=dict(count=len(a),base=sum(a)/len(a),split=sum(b)/len(b),
                         improved=sum(x>y for x,y in zip(a,b)),worse=sum(x<y for x,y in zip(a,b)))
    return dict(seed=seed,inputs=hashlib.sha256(data).hexdigest(),groups=report,
                elfs=[hashlib.sha256(Path(image).read_bytes()).hexdigest() for image in (base,split)])


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2))
