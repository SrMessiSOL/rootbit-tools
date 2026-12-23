"""Costed branch synthesis and copy coalescing on the pinned finance CFG."""
import re
from .language import check


def synthesize(weights=(1,1,1,1)):
    """Shortest valid decision list with cheapest weighted path for selectors 1..4."""
    import z3 as z
    x=z.BitVec('selector',64)
    reference=z.If(x==0,0,z.If(x==1,1,z.If(x==2,2,3)))
    # 0 rejects, 1 wallet, 2 falls through to claim, 3 selects either swap.
    choices=[(op,k,leaf) for op in (0x15,0x25,0xb5,0x55)
             for k in range(5) for leaf in (0,1,3)]
    def pred(op,k,v):
        return {21:v==k,37:v>k,181:v<=k,85:v!=k}[op]
    def cost(seq):
        return sum(w*next((j for j,(op,k,_) in enumerate(seq,1) if pred(op,k,n)),len(seq))
                   for n,w in enumerate(weights,1))
    # Three distinct non-fallthrough leaves require at least three branches.
    # Retain only tests covering some remaining input, with no wrong target.
    def search(domain,prefix):
        if not domain-{2}:
            yield prefix
        elif len(prefix)<3:
            for op,k,leaf in choices:
                taken={i for i in domain if pred(op,k,i)}
                if taken and all(min(i,3)==leaf for i in taken):
                    yield from search(domain-taken,prefix+((op,k,leaf),))
    best=min(search(set(range(5)),()),key=lambda seq:(len(seq),cost(seq),seq))
    value=z.IntVal(2)
    for op,k,leaf in reversed(best):
        test={21:x==k,37:z.UGT(x,k),181:z.ULE(x,k),85:x!=k}[op]
        value=z.If(test,leaf,value)
    s=z.Solver()
    s.add(z.ULE(x,4),value!=reference)
    check(s.check()==z.unsat,'invalid dispatch')
    return best


def effects(ins):
    op,d,s,off,k,_=ins
    if op==0x85:
        # No coalescing across calls or ABI boundaries.
        return set(range(11)),set(range(6))
    if op==0x95:
        return {0},set()
    if op in (0,5):
        return set(),set()
    if op%8==1:
        return {s},{d}
    uses={s} if op&8 else set()
    if op%8 in (2,3,5):
        return uses|{d},set()
    return (uses if op in (24,183,191,188) else uses|{d}),{d}


def coalesce(a):
    # Fixed point liveness includes both branch successors. Restrict rewrites
    # to the main procedure so call-preserved arguments retain their ABI.
    end=a.labels['power']
    changes=[]
    while True:
        edges=[]
        pred=[set() for _ in a.insns]
        live=[set() for _ in a.insns]
        for i,ins in enumerate(a.insns[:end]):
            op,_,_,target,_,_=ins
            succ=[] if op in (5,149) else [i+1]
            if isinstance(target,str):
                succ.append(a.labels[target])
            for j in succ:
                pred[j].add(i)
            edges.append(succ)
        changed=True
        while changed:
            changed=False
            for i in reversed(range(end)):
                read,write=effects(a.insns[i])
                new=read|(set().union(*(live[j] for j in edges[i]))-write)
                if new!=live[i]:
                    live[i]=new
                    changed=True
        for i,(op,d,s,_,_,_) in enumerate(a.insns[:end]):
            if op!=191 or s==1 or d<=1:
                continue
            todo=[i+1]
            region=set()
            while todo:
                j=todo.pop()
                if j in region or j>=end or (d not in live[j] and not any(d in live[k] for k in edges[j])):
                    continue
                read,write=effects(a.insns[j])
                if (s in write or (d in write and any(s in live[k] for k in edges[j]))
                        or a.insns[j][0] in (133,149) or j<=i):
                    break
                region.add(j)
                todo.extend(edges[j])
            else:
                if not region or any(pred[j]-region-{i} for j in region):
                    continue
                for j in region:
                    o,u,v,b,k,t=a.insns[j]
                    a.insns[j]=(o,s if u==d and o not in (0,5) else u,
                                s if v==d and o&8 and o!=24 else v,b,k,
                                re.sub(r'\br'+str(d)+r'\b','r'+str(s),t))
                changes.append((i,d,s))
                a.insns.pop(i)
                for label,pos in a.labels.items():
                    if pos>i:a.labels[label]-=1
                a.repeat_bounds={p-(p>i):n for p,n in a.repeat_bounds.items()}
                break
        else:
            return changes


def optimize(a):
    check([ins[:3] for ins in a.insns[29:33]]==
          [(37,4,0),(21,4,0),(37,4,0),(21,4,0)],'dispatch layout')
    labels={leaf:a.insns[i][3] for leaf,i in [(0,32),(1,30),(3,31)]}
    for i,(op,k,leaf) in enumerate(synthesize(),30):
        a.insns[i]=(op,4,0,labels[leaf],k,f'branch {op:#x} r4 {k} -> {labels[leaf]}')
    return coalesce(a)
