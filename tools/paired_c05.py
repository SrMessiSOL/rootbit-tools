"""Replay the two pinned selector traces, with per-case comparisons to both releases."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

REPORT=Path(__file__).resolve().parents[1]/'reports/4.0-dev6'


def digest(data):
    return sha256(data).hexdigest()


def run(folder,runner,image):
    inputs=json.loads((REPORT/'results.json').read_bytes())['inputs']
    pins={}
    for name,file in [('dev5','dev5.txt'),('rootbit','receipts.txt')]:
        pins[name]={s:h for s,tag,_,h in (line.split() for line in
                    (REPORT/file).read_text().splitlines()) if tag==name}
    def batch(seed):
        def lines(tag,h):
            data=(folder/seed/(tag+'.csv')).read_bytes()
            if digest(data)!=h:
                raise ValueError((seed,tag))
            return data.splitlines()
        full=lines('full',inputs[seed])
        cost=[lines(tag,hs[seed]) for tag,hs in pins.items()]
        out={}
        for op in (2,6):
            start=(op-1)*10000
            cases=[row.split(b',') for row in full[start:start+10000]]
            if len(cases)!=10000 or any(int(r[1])!=op for r in cases):
                raise ValueError('input order')
            payload=b''.join(b' '.join(r[1:11])+b'\n' for r in cases)
            raw=subprocess.check_output([runner,image,'--cu'],input=payload,timeout=400)
            stats=[0]*9
            for i,(case,line) in enumerate(zip(cases,raw.splitlines(),strict=True)):
                cu,status,*data=line.split()
                if status!=b'0' or data!=case[11:]:
                    raise ValueError((seed,op,i,case,line))
                old,new=[int(trace[start+i+1].split(b',')[4]) for trace in cost]
                cu=int(cu)
                for j,v in enumerate([old,new,cu]):stats[j]+=v
                for j,ref in enumerate([old,new]):
                    stats[3+3*j+(cu>=ref)+(cu>ref)]+=1
            out[op]=dict(stats=stats,sha256=digest(raw))
        return out
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches=dict(zip(inputs,pool.map(batch,inputs),strict=True))
    totals={}
    for op in (2,6):
        total=list(map(sum,zip(*(b[op]['stats'] for b in batches.values()))))
        totals[op]=dict(means=[x/100000 for x in total[:3]],vs_dev5=total[3:6],vs_dev6=total[6:])
    return dict(elf=digest(image.read_bytes()),bytes=image.stat().st_size,totals=totals,batches=batches)


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2))
