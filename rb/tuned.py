"""Forward unsigned bounds for acyclic fixed-layout sBPF."""
from .sbpf import Assembler, JUMPS, LOAD

MAX=(1<<64)-1
ANY=(0,MAX)


def const(x):
    return (x&MAX,)*2


def arithmetic(op,x,y):
    a,b=x
    c,d=y
    if op==7 and b+d<=MAX:return a+c,b+d
    if op==23 and a>=d:return a-d,b-c
    if op==39 and b*d<=MAX:return a*c,b*d
    if op==55 and c:return a//d,b//c
    if op==151 and c:return 0,min(b,d-1)
    if op==87:return 0,min(b,d)
    return ANY


def refine(op,x,y):
    a,b=x
    c,d=y
    if op==21:return (max(a,c),min(b,d))
    if op==85 and c==d:return a+(a==c),b-(b==c)
    if op in (37,53):return max(a,c+(op==37)),b
    if op in (165,181):return a,min(b,d-(op==165))
    return x


def ranges(c,edges,frozen,erase,calls=None):
    inverse={21:85,85:21,37:181,53:165,165:53,181:37}
    swap={21:21,85:85,37:165,53:181,165:37,181:53}
    incoming={0:{}}
    labels=set(c.labels.values())
    no_carry=None
    for i,(op,d,s,o,k,_) in enumerate(c.insns):
        state=incoming.pop(i,{})
        if calls is not None and op==133:calls.append((i,state.copy()))
        base=op&~8
        x=state.get(d,ANY)
        y=state.get(s,ANY) if op&8 else const(k)
        carry=no_carry if i not in labels else None
        no_carry=None
        # The fixed ABI instruction bytes are immutable. Track the originating
        # offset until a register is overwritten or the paths disagree.
        track=getattr(c,'precision',False)
        if track and (op in LOAD.values() or op==24 or op&7==7):
            state.pop(20+d,None)
        if i in frozen:state={}
        elif op==133:state={r:v for r,v in state.items() if r<0 or 6<=r<=10 or r>=100000}
        elif op==123 and d==10:state[o]=state.get(s,ANY)
        elif track and op==121 and s==1 and o>=c.fixed:
            state[20+d]=(o,o)
            state[d]=state.get(100000+o,ANY)
        elif op in LOAD.values():state[d]=state.get(o,ANY) if s==10 else ANY
        elif op in (183,191):state[d]=y
        elif op==24:state[d]=const(k+(c.insns[i+1][4]<<32))
        elif op&7==7:
            state[d]=arithmetic(base,x,y)
            if base==7 and x[1]+y[1]<=MAX and not (op&8 and d==s):
                no_carry=(d,s,k,bool(op&8))
        for j in edges[i]:
            out=state.copy()
            if base in JUMPS.values():
                taken=j!=i+1
                # When a branch targets its own fallthrough the edge is unconditional.
                if len(edges[i])==2 and edges[i][0]==edges[i][1]:pass
                else:
                    cmp=base if taken else inverse[base]
                    out[d]=refine(cmp,x,y)
                    if op&8 and d!=s:out[s]=refine(swap[cmp],y,x)
                    if track:
                        for reg in ((d,s) if op&8 else (d,)):
                            lo,hi=out.get(20+reg,ANY)
                            if lo==hi:out[100000+lo]=out[reg]
                    if any(l>h for l,h in out.values()):continue
            if j in incoming:
                prev=incoming[j]
                out={r:(min(v[0],prev[r][0]),max(v[1],prev[r][1])) for r,v in out.items() if r in prev}
            incoming[j]=out
        if i in frozen:continue
        if base in JUMPS.values():
            a,b=refine(base,x,y)
            if a>b or (base==165 and carry==(d,s,k,bool(op&8))):
                erase.add(i)


def coalesce(c,live,edges,frozen,erase):
    # Sink definitions to the result register for single-entry ALU chains.
    code=c.insns
    labels=set(c.labels.values())
    for i in range(len(code)-1,0,-1):
        op,d,s,off,k,t=code[i]
        if (op!=191 or s not in (2,3) or d in (1,10) or i in frozen or i in erase
                or i in labels or s in live[i+1]):continue
        j=i-1
        while (j>=0 and code[j][0]&7==7 and code[j][1]==s and
               code[j][0] not in (191,183) and (not code[j][0]&8 or code[j][2] not in (s,d))
               and j not in labels and j not in erase and j not in frozen):j-=1
        if j<0 or j in erase or j in frozen:continue
        kind,r,src,o,n,text=code[j]
        if r!=s or kind not in (191,183,121):continue
        for pc in range(j,i):
            typ,_,a,b,v,text=code[pc]
            code[pc]=(typ,d,a,b,v,text.replace('r'+str(s),'r'+str(d),1))
        if kind==191 and src==d:erase.add(j)
        erase.add(i)


def promote(c,live,frozen,erase,edges):
    # Frame slots whose live ranges stay inside one physical arm can live in
    # a spare register. Include definitions and volatile call clobbers.
    start=0
    code=c.insns
    for end,row in enumerate(code):
        if row[0]!=149:continue
        first=start
        start=end+1
        if any(i in frozen for i in range(first,end+1)):continue
        slots={}
        for i in range(first,end):
            op,d,s,o,k,t=code[i]
            if i in erase:continue
            if (op==123 and d==10) or (op==121 and s==10):
                slots.setdefault(o,[]).append(i)
        blocked=set()
        for slot,uses in sorted(slots.items(),key=lambda pair:-len(pair[1])):
            if len(uses)<2 or slot in live[first] or any(slot in live[j] for i,targets in enumerate(edges) for j in targets if (first<=i<=end)!=(first<=j<=end)):
                continue
            choices=set(range(10))-{1}-blocked
            for i in range(uses[0],uses[-1]+1):
                op,d,s,o,k,t=code[i]
                choices.difference_update(live[i])
                if op==133:choices.difference_update(range(6))
                if op&7==7 or op in LOAD.values() or op==24:choices.discard(d)
            if not choices:continue
            r=max(choices)
            blocked.add(r)
            for i in uses:
                op,d,s=code[i][:3]
                a=Assembler()
                if op==123:a.mov(r,s)
                else:a.mov(d,r)
                if a.insns:code[i]=a.insns[0]
                else:erase.add(i)


def selective(c,live,edges,frozen):
    """Sink input loads down a tree until a use, clobber, or control-flow join."""
    code=c.insns
    preds=[0]*(len(code)+1)
    for children in edges:
        for child in children:preds[child]+=1
    insert={}
    remove=set()
    budget=0 if getattr(c,"precision",False) else 48
    for i in reversed(range(len(code))):
        op,d,s,o,k,t=code[i]
        if op!=121 or s!=1 or o<10352 or d in (1,10) or i in frozen:continue
        pending=[i+1]
        sites=[]
        skipped=False
        while pending:
            j=pending.pop()
            if d not in live[j]:
                skipped=True
                continue
            kind,r,src,off,imm,_=code[j]
            if preds[j]>1:
                sites=None
                break
            if j in frozen or any(preds[child]>1 for child in edges[j]) or (len(edges[j])==2 and not (kind in (37,181,85) and 0<=imm<=63)):
                sites.append(j)
                continue
            # Cross only comparisons, unrelated register loads and output
            # stores to disjoint lower offsets. No calls or changes to r1.
            if ((kind&~8 in JUMPS.values() and r!=d and not (kind&8 and src==d))
                    or (kind==121 and src==1 and r not in (1,d))
                    or (kind==123 and r==1 and src!=d and off+8<=o)
                    or (kind==183 and r not in (1,d)) or kind==5):
                pending.extend(edges[j])
            else:sites.append(j)
        if not sites or not skipped or len(sites)-1>budget:continue
        budget-=len(sites)-1
        remove.add(i)
        for j in sites:insert.setdefault(j,[]).append(code[i])
    new=[]
    reloc=[]
    for i,row in enumerate(code):
        reloc.append(len(new))
        new.extend(insert.get(i,()))
        if i not in remove:new.append(row)
    reloc.append(len(new))
    c.insns=new
    c.labels={k:reloc[i] for k,i in c.labels.items()}
    c.sections=[(k,reloc[i]) for k,i in c.sections]


def consume(c,live,frozen,erase):
    # A copied temporary may consume its original when the original dies
    # and the temporary is never read beyond this straight-line chain.
    labels=set(c.labels.values())
    code=c.insns
    for i,(op,d,s,o,k,t) in enumerate(code):
        if op!=191 or s in (1,10) or d in (1,10) or i in frozen or i in erase:continue
        if s in live[i+1]:continue
        j=i+1
        while j<len(code) and j not in labels and j not in frozen and j not in erase:
            kind,r,src,off,n,text=code[j]
            if kind&7==7 and kind not in (183,191) and r==d and not (kind&8 and src==s):
                pass
            elif kind in (123,191) and src==d:pass
            elif kind&7==7 and kind&8 and src==d and r!=s:pass
            elif kind&~8 in JUMPS.values() and off in c.failures.values():pass
            else:break
            if d not in live[j+1]:
                for pc in range(i+1,j+1):
                    typ,r,src,off,v,txt=code[pc]
                    code[pc]=(typ,s if r==d else r,s if src==d and (typ&8 or typ==123) else src,off,v,
                              txt.replace('r'+str(d),'r'+str(s)))
                erase.add(i)
                break
            j+=1
