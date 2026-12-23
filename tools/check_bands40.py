"""Additional offline paired samples and dispatch cost audit. Not C06 scoring."""
import json
from pathlib import Path
import subprocess
import sys
from compare_c05 import compare
from routes_c04 import cases, oracle, program


def audit(runner,base,new):
    source=program()
    valid=[(row,v) for row in cases(40401) if (v:=oracle(source,row))[0]==0]
    payload=''.join(' '.join(map(str,row))+'\n' for row,_ in valid).encode()
    traces=[]
    for image in (base,new):
        raw=subprocess.check_output([runner,image,'--cu'],input=payload,timeout=120)
        rows=[list(map(int,line.split())) for line in raw.splitlines()]
        if [r[1:] for r in rows]!=[v for _,v in valid]:
            raise ValueError('state mismatch')
        traces.append([r[0] for r in rows])
    stats={}
    for ((row,_),a,b) in zip(valid,*traces,strict=True):
        v=stats.setdefault(row[0],[0,0,0,0,0])
        v[0]+=a
        v[1]+=b
        v[2+(b>=a)+(b>a)]+=1
    return dict(accepted_costs=stats,pairs=[compare(runner,base,new,seed) for seed in (40501,40502,40504)])


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
