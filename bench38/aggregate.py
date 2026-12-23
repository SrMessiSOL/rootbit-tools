if not __debug__:
    raise RuntimeError("Aggregation requires Python assertions")
from pathlib import Path
from collections import Counter
import hashlib, csv, json, math
NAMES = dict(rootbit="Rootbit", assembly="Handwritten sBPF", c="Optimized C",
             rust="Optimized Rust", lean="Lean-SVM", pinocchio="Pinocchio",
             anchor="Anchor", typesol="TypeSOL", quasar="Quasar", rattle="Rattle",
             sated="Sated", crust="Crust")
OPS = ["Wallet allowance", "Receipt claim", "Input-fee swap", "Output-fee swap",
       "Add liquidity", "Remove liquidity", "Pump purchase", "Fee schedule",
       "Vesting", "Vault coverage", "Rent transition", "Compute budget",
       "Leader priority", "Block admission"]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
seeds=Path('seeds').read_text().split()
assert len(set(seeds))==10
rows=[line.split() for line in Path('run.log').read_text().splitlines()]
assert len(rows)==120
assert {(s,n) for s,n,*_ in rows}=={(s,n) for s in seeds for n in NAMES}
pins={n:h for _,n,h,_ in rows}
assert pins['rootbit']==sha('candidate.so')
assert all(pins[n]==h and sha(Path(s,n+'.csv'))==out for s,n,h,out in rows)
stats={n:Counter() for n in NAMES}
sizes={}
totals={n:[0]*14 for n in NAMES}
outcomes=[[0,0,0] for _ in OPS]
inputs={}
for seed in seeds:
    inputs[seed]=sha(Path(seed,'full.csv'))
    series=[]
    for name in NAMES:
        values=[]
        with open(Path(seed,name+'.csv'),'rb') as f:
            assert next(f).strip()==b'impl,group,operation,case,cu,bytes'
            expected=('rootbit' if name=='crust' else name).encode()
            for i,line in enumerate(f):
                tag,group,op,case,cu,size=line.split(b',')
                assert tag==expected and group==b'full' and int(op)==i//10000+1 and int(case)==i%10000
                assert sizes.setdefault(name,int(size))==int(size)
                values.append(int(cu))
        assert len(values)==140000
        stats[name].update(values)
        series.append(values)
        for i in range(14):totals[name][i]+=sum(values[10000*i:10000*(i+1)])
    for i,(score,*others) in enumerate(zip(*series)):
        fastest=min(others)
        outcomes[i//10000][(score>fastest)-(score<fastest)+1]+=1
    print(seed,flush=True)
def metrics(n):
    count=0
    for cu,c in sorted(stats[n].items()):
        count+=c
        if count>=1330000:break
    return dict(name=NAMES[n],mean=sum(totals[n])/1400000,p95=cu,maximum=max(stats[n]),bytes=sizes[n],sha256=pins[n])
order=sorted(NAMES,key=lambda n:sum(totals[n]))
results=[metrics(n) for n in order]
with open('operations.csv','w') as f:
    writer=csv.writer(f)
    writer.writerow(['operation',*[NAMES[n] for n in order],'wins','ties','losses'])
    for i,op in enumerate(OPS):
        writer.writerow([op,*[totals[n][i]/100000 for n in order],*outcomes[i]])
summary=dict(samples_per_operation=100000,inputs=inputs,results=results,outright_operations=sum(totals['rootbit'][i]<min(totals[n][i] for n in order if n!='rootbit') for i in range(14)),wins_ties_losses=list(map(sum,zip(*outcomes))))
Path('results.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary['outright_operations'],summary['wins_ties_losses'])
for v in results:print(v['name'],v['mean'],v['p95'],v['maximum'],v['bytes'])
