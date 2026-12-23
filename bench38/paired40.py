"""Compare two executions on identical ordered inputs, checking both trace pins."""
import csv
from collections import Counter
from pathlib import Path
from .shared39 import require
from .select40 import digest
import json


def compare(folder, report, previous, output):
    old=json.loads((previous/'results.json').read_text())
    pin=next(r for r in old['results'] if r['name']=='Rootbit')
    new=json.loads((report/'results.json').read_text())
    current=next(r for r in new['results'] if r['name']=='Rootbit')
    baseline='dev5' if (report/'dev5.txt').exists() else 'dev4'
    version='dev6' if baseline=='dev5' else 'dev5'
    logs={}
    for file,tag in [(baseline+'.txt',baseline),('receipts.txt','rootbit')]:
        rows=[line.split() for line in (report/file).read_text().splitlines()]
        logs[tag]={s:(p,h) for s,n,p,h in rows if n==tag}
        require(set(logs[tag])==set(new['inputs']) and len(logs[tag])==10)
    stats=Counter()
    totals=[[0,0,0,0,0] for _ in range(14)]
    for seed,h in new['inputs'].items():
        path=folder/seed
        require(digest(path/'full.csv')==h)
        for tag,data in [(baseline,pin),('rootbit',current)]:
            require(logs[tag][seed]==(data['sha256'],digest(path/(tag+'.csv'))))
        with (path/(baseline+'.csv')).open() as f,(path/'rootbit.csv').open() as g:
            require(next(f)==next(g))
            count=0
            for oldrow,newrow in zip(csv.reader(f),csv.reader(g),strict=True):
                require(oldrow[:4]==newrow[:4]==['rootbit','full',str(count//10000+1),str(count%10000)])
                require(int(oldrow[5])==pin['bytes'] and int(newrow[5])==current['bytes'])
                a,b=int(oldrow[4]),int(newrow[4])
                require(min(a,b)>0)
                stats[a]+=1
                row=totals[count//10000]
                row[0]+=a
                row[1]+=b
                row[2+(b>=a)+(b>a)]+=1
                count+=1
            require(count==140000)
    with (report/'operations.csv').open() as f:
        ops=list(csv.DictReader(f))
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(['operation',baseline,version,'faster','equal','slower'])
    for op,(a,b,*counts) in zip(ops,totals,strict=True):
        require(b/100000==float(op['Rootbit']))
        writer.writerow([op['operation'],a/100000,b/100000,*counts])
    p95=next(v for v in sorted(stats) if sum(c for k,c in stats.items() if k<=v)>=1330000)
    return dict(previous_mean=sum(v*c for v,c in stats.items())/1400000,
                previous_p95=p95,previous_maximum=max(stats),outcomes=[sum(r[i] for r in totals) for i in range(2,5)])


if __name__=='__main__':
    import sys
    folder,report,previous=map(Path,sys.argv[1:])
    with (report/'paired.csv').open('w') as out:
        print(json.dumps(compare(folder,report,previous,out),indent=2))
