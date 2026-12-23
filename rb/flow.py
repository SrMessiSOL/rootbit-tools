"""Forward value numbering and backward register/frame liveness on the fixed ABI."""
from .sbpf import JUMPS, LOAD, STORE, Assembler, ALU

reverse={v:k for k,v in {**JUMPS,**ALU}.items()}


def optimize(c):
    for n in range(13 if getattr(c,"fused",False) else 11 if getattr(c,"compact_wide",False) else 6 if getattr(c,"tuned",False) else 3):
        sweep(c,n)
    if getattr(c,"range_opt",False):
        for n in (13,14,15,16,17,18,19,20,21,22,23):
            sweep(c,n)
    if getattr(c,"fused",False):
        from .compact import fuse_floor_pair
        fuse_floor_pair(c)


def sweep(c,n):
    code=c.insns
    if any((op in STORE.values() and d==10 or op in LOAD.values() and s==10)
           and (op not in (123,121) or off%8) for op,d,s,off,_,_ in code):
        return
    if any(op in (0x72,0x7a) or op==133 and txt not in ('local ratio','local power')
           and not txt.startswith('local L') for op,_,_,_,_,txt in code):
        return
    # Leave the paired leaf and its local helper intact for translation validation.
    frozen=set()
    for i,(op,d,s,o,k,t) in enumerate(code):
        if op==119 and k==42:
            frozen.update(range(i-1,i+(127 if getattr(c,"range_opt",False) else 149)))
    successors=[]
    for i,(op,d,s,o,k,t) in enumerate(code):
        edges=[] if op in (5,149) else [i+1]
        if isinstance(o,str) and o not in c.failures.values():
            if o not in c.labels or c.labels[o]<=i:return
            edges.append(c.labels[o])
        successors.append(edges)
    if any(op==133 and i not in frozen and t not in ('local ratio','local power')
           for i,(op,d,s,o,k,t) in enumerate(code)):return
    # An intersection at each join keeps only values available on every incoming edge.
    preserve=getattr(c,"compact_wide",False)
    incoming={0:{1:("base",)} if preserve else {}}
    erase=set()
    for i,(op,d,s,o,k,t) in enumerate(code):
        state=incoming.pop(i,{})
        # Forward the defining register through move chains and stores.
        # Restrict to scalar temporaries so ABI pointer identity stays explicit.
        if i not in frozen and s in (2,3) and s in state and (op==191 or op==123):
            alias=next((r for r in (0,4,5,6,7,8,9) if state.get(r)==state[s]),None)
            if alias is not None and d!=alias:
                a=Assembler()
                if op==191:a.mov(d,alias)
                else:a.store(d,o,alias)
                code[i]=a.insns[0]
                s=alias
        if getattr(c,'tuned',False) and i not in frozen:
            if op==24:
                value=k+(code[i+1][4]<<32)
                if (1<<64)-(1<<31)<=value<1<<64:
                    a=Assembler()
                    a.const(d,value-(1<<64))
                    code[i]=a.insns[0]
                    erase.add(i+1)
            if preserve and op&~8 in JUMPS.values() and d in state:
                alias=next((r for r in range(d+1,10) if state.get(r)==state[d]),None)
                if alias is not None:
                    a=Assembler()
                    a.branch(reverse[op&~8],alias,s if op&8 else k,o,reg=bool(op&8))
                    code[i]=a.insns[0]
                    d=alias
            # Use an equivalent live register directly in a comparison or ALU source.
            if op&8 and (op&~8 in JUMPS.values() or op&~8 in ALU.values()) and s in (2,3) and s in state:
                src=next((r for r in (0,4,5,6,7,8,9) if state.get(r)==state[s]),None)
                if src is not None:
                    a=Assembler()
                    if op&7==7:a.alu(reverse[op&~8],d,src,reg=True)
                    else:a.branch(reverse[op&~8],d,src,o,reg=True)
                    code[i]=a.insns[0]
                    s=src
        if i in frozen:state={}
        elif op==133:
            state={key:v for key,v in state.items() if key<0 or key>=6 or (preserve and key==1)}
            state[0]=("return",i)
        elif op==123 and d==10:
            if s in state and state.get(o)==state[s]:erase.add(i)
            state[o]=state.get(s,('unknown',i))
        elif op in LOAD.values() or op in (183,191):
            value=('def',i)
            if op==121 and s==10:value=state.get(o,value)
            elif (n >= 13 and c.fixed and op==121 and s==1 and o>=c.fixed
                  and state.get(1)==('base',)):
                # The fixed ABI puts immutable instruction data after the output.
                value=('input',o)
            elif op==191:value=state.get(s,value)
            elif op==183:value=('imm',k)
            if state.get(d)==value:erase.add(i)
            elif op==121 and s==10:
                a=Assembler()
                if value[0]=='imm':a.const(d,value[1])
                elif value[0]=='input' and state.get(1)==('base',):
                    a.load(d,1,value[1])
                else:
                    src=next((r for r in range(10) if state.get(r)==value),None)
                    if src is not None:a.mov(d,src)
                if a.insns:code[i]=a.insns[0]
            if op==121 and s==10:
                state[o]=value
                # A staging slot often copies a live local. Read that local directly.
                if i not in erase and not a.insns:
                    original=next((slot for slot,v in state.items() if o<slot<0 and v==value),None)
                    if original is not None:
                        a.load(d,10,original)
                        code[i]=a.insns[0]
            state[d]=value
        elif op&~8 in JUMPS.values() or op&7==7:
            arg=state.get(s) if op&8 else ('imm',k)
            if arg and arg[0]=='imm' and 0<=arg[1]<1<<31:
                if op&8 and (op&~8 in JUMPS.values() or op&~8 in ALU.values()) and not (op in (63,159) and arg[1]==0):
                    a=Assembler()
                    if op&7==7:a.alu(reverse[op&~8],d,arg[1])
                    else:a.branch(reverse[op&~8],d,arg[1],o)
                    code[i]=a.insns[0]
                if op&~8 in JUMPS.values() and state.get(d,('?',))[0]=='imm':
                    x,y=state[d][1]%(1<<64),arg[1]
                    if not {21:x==y,85:x!=y,37:x>y,53:x>=y,165:x<y,181:x<=y}[op&~8]:
                        erase.add(i)
            if op&7==7:state[d]=('def',i)
        elif op==24:
            value=('wide',k,code[i+1][4]) if preserve else ('def',i)
            if state.get(d)==value:erase.update((i,i+1))
            state[d]=value
        if (getattr(c,"fused",False) and op==85 and o in c.failures.values()
                and i not in frozen):
            # Successful fallthrough fixes the checked value. In particular
            # adjacent floor divisions can share the zero rounding mode.
            state[d]=('imm',k)
        for j in successors[i]:
            if j in incoming:
                incoming[j]={r:v for r,v in state.items() if incoming[j].get(r)==v}
            else:incoming[j]=state.copy()
    if getattr(c,"tuned",False):
        from .tuned import ranges
        calls=[] if n==0 and getattr(c,"precision",False) else None
        ranges(c,successors,frozen,erase,calls)
    live={len(code):set()}
    for i in reversed(range(len(code))):
        op,d,s,o,k,t=code[i]
        used=set().union(*(live[j] for j in successors[i]))
        live[i]=used
        if i in frozen:
            if i-1 not in frozen and op==191 and (d,s)==(2,0):
                used.clear()
                used.update((0,1,6,8,9))
            else:used.update(range(10))
            continue
        if i in erase or op in (0,5):continue
        if op==149:used.add(0)
        elif op==133:
            used.difference_update((0,2,3,4,5) if preserve else range(6))
            used.update((2,3,4,5) if t=='local ratio' else (2,3))
        elif op in STORE.values():
            if d==10:
                if o not in used:
                    erase.add(i)
                    continue
                used.discard(o)
            used.update((d,s))
        elif op&~8 in JUMPS.values():
            used.add(d)
            if op&8:used.add(s)
        elif op in LOAD.values() or op in (183,191,24):
            if d not in used:
                erase.add(i)
                if op==24:erase.add(i+1)
                continue
            used.discard(d)
            if op in LOAD.values():used.add(o if s==10 else s)
            if op==191:used.add(s)
        elif op&7==7:
            if getattr(c,"tuned",False) and d not in used and op&~8 in (7,23,39,55,151,87) and (op&~8 not in (55,151) or (not op&8 and k>0)):
                erase.add(i)
                continue
            used.add(d)
            if op&8:used.add(s)
        else:used.update(range(10))
    if getattr(c,"tuned",False):
        from .tuned import coalesce,promote,consume
        if n==(12 if getattr(c,"fused",False) else 10 if getattr(c,"compact_wide",False) else 5):
            from .tuned import selective
            selective(c,live,successors,frozen)
            return
        if n==13:
            from .ranges35 import promote as color
            color(c,live,successors,frozen,erase)
        elif n == 21 and not erase:
            from .ranges35 import simplify
            erase.update(simplify(c,frozen))
        elif n in (17,19) and not erase:
            from .ranges35 import retarget
            erase.update(retarget(c,live,frozen))
        elif n==9 and getattr(c,"fused",False):
            from .compact import guarded
            guarded(c,live,frozen,erase)
        elif 7<=n<12 and getattr(c,"fused",False):
            from .compact import regions
            regions(c,live,successors,frozen,erase)
        elif 5<=n<10 and getattr(c,"compact_wide",False):
            from .compact import reuse
            reuse(c,live,frozen,erase)
        elif n==4 and getattr(c,"precision",False):
            from .precision import forward_returns
            forward_returns(c,live,frozen,erase)
        elif n in (2,4):consume(c,live,frozen,erase)
        elif n==1:promote(c,live,frozen,erase,successors)
        else:coalesce(c,live,successors,frozen,erase)
    new=[]
    reloc=[]
    for i,row in enumerate(code):
        reloc.append(len(new))
        if i not in erase:new.append(row)
    reloc.append(len(new))
    if getattr(c,"precision",False) and n==0:
        from .precision import specialize
        calls=[(reloc[i],state) for i,state in calls]
    c.insns=new
    c.labels={k:reloc[i] for k,i in c.labels.items()}
    c.sections=[(k,reloc[i]) for k,i in c.sections]
    if getattr(c,"precision",False) and n==0:specialize(c,calls)
