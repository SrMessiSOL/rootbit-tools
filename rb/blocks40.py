"""Costed fee blocks and shared exit rewrites for the verified finance layout."""
from .language import check


def fee_program(high_last):
    # A program is a sequence of (action, operand, relative branch distance).
    if high_last:
        return (('gt',10000000,4),('div',2,0),('le',2500000,4),
                ('set',2500000,0),('jump',0,2),('div',10,0),('add',1500000,0))
    return (('le',10000000,3),('div',10,0),('add',1500000,0),
            ('jump',0,3),('div',2,0),('le',2500000,1),('set',2500000,0))


def select_fee(weights=(1,1,8)):
    import z3 as z
    n=z.Int('amount')
    def evaluate(block,pc,x):
        if pc==len(block):return x,0
        op,k,skip=block[pc]
        if op in ('gt','le'):
            a,m=evaluate(block,pc+skip+1,x)
            b,l=evaluate(block,pc+1,x)
            cond=x>k if op=='gt' else x<=k
            return z.If(cond,a,b),1+z.If(cond,m,l)
        y,cost=evaluate(block,pc+1+skip,{'div':lambda:x/k,'add':lambda:x+k,
                'set':lambda:z.IntVal(k),'jump':lambda:x}[op]())
        return y,cost+1
    target=z.If(n/2<=2500000,n/2,2500000)+z.If(n>10000000,(n-10000000)/10,0)
    candidates=[]
    for last in (False,True):
        result,cost=evaluate(fee_program(last),0,n)
        solver=z.Solver()
        solver.add(n>=0,n<2**64,z.Or(result!=target,result>=2**64))
        check(solver.check()==z.unsat,'unproved fee block')
        counts=[z.simplify(z.substitute(cost,(n,z.IntVal(v)))).as_long()
                for v in (0,7500000,10000001)]
        candidates.append((sum(x*y for x,y in zip(counts,weights,strict=True)),last))
    return min(candidates)[1]


def fee_words(dst,last):
    ops={'gt':37,'le':181,'jump':5,'div':55,'set':183,'add':7}
    return [(ops[op],dst if op!='jump' else 0,off,k) for op,k,off in fee_program(last)]


def lower(a,fees):
    # A successful false rent transition can share the three-store zero
    # tail. On true paths the old eager zero was overwritten by one.
    pos=a.labels['clear37_120']-333
    check(a.insns[pos][:5]==(122,1,0,120,0) and a.insns[pos+21][:5]==(122,1,0,120,1),
          'rent writes changed')
    check(a.labels[a.insns[pos+22][3]]==pos+334,'rent exit')
    for pc in range(pos+18,pos+21):
        op,d,s,target,k,t=a.insns[pc]
        check(a.labels[target]==pos+22,'unexpected conditional tail')
        a.insns[pc]=(op,d,s,'clear37_120',k,t.replace(target,'clear37_120'))
    if fees and select_fee():
        for src,dst in ((0,9),(5,4)):
            sites=[i for i,t in enumerate(a.insns) if t[:3]==(191,dst,src) and
                   a.insns[i+1][0]==181 and a.insns[i+1][4]==10000000]
            check(len(sites)==1,'fee block selection')
            start=sites[0]+1
            for i,(op,d,off,k) in enumerate(fee_words(dst,True),start):
                target=0
                if off:
                    target=f'fee40_{dst}_{i}'
                    a.labels[target]=i+1+off
                a.insns[i]=(op,d,0,target,k,f'fee {op:#x} r{d} {k} {target}')
    a.insns.pop(pos)
    for name,index in a.labels.items():
        if index>pos:a.labels[name]-=1
    a.repeat_bounds={p-(p>pos):n for p,n in a.repeat_bounds.items()}
