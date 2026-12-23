"""Coalesce a dying source into its destination's register lifetime."""
import re
from .sbpf import JUMPS, LOAD, STORE


def reuse(c,live,frozen,erase):
    code=c.insns
    labels=set(c.labels.values())
    touched=set()
    for i,(op,d,s,*_) in enumerate(code):
        if op!=191 or i in touched or i in frozen or i in erase or s in (1,10) or d in (1,10) or s in live[i+1]:continue
        # Restrict rewrites to single-entry chains with no competing use
        # of the original register. A failure edge exits with a constant.
        for j in range(i+1,len(code)):
            if j in labels or j in frozen or j in erase or j in touched:break
            k,a,b,o,v,t=code[j]
            if k in (5,133,149) or k in LOAD.values() or k==24:break
            if k&~8 in JUMPS.values() and o not in c.failures.values():break
            if k not in STORE.values() and k&7!=7 and k&~8 not in JUMPS.values():break
            if a==s or (k in STORE.values() or k&8) and b==s:break
            if d in live[j+1]:continue
            for h in range(i+1,j+1):
                k,a,b,o,v,t=code[h]
                code[h]=(k,s if a==d else a,s if b==d else b,o,v,
                         re.sub(r'\br'+str(d)+r'\b','r'+str(s),t))
                touched.add(h)
            erase.add(i)
            break


def regions(c,live,edges,frozen,erase):
    """Coalesce copies across single-entry regions, including select diamonds."""
    code=c.insns
    parents=[set() for _ in code]+[set()]
    for i,children in enumerate(edges):
        for j in children:parents[j].add(i)
    busy=set(erase)|frozen
    for i,(op,d,s,*_) in enumerate(code):
        if op!=191 or i in busy or d in (1,10) or s in (1,10) :continue
        if s in live[i+1] and not (i+1<len(code) and (code[i+1][0]&~8 in JUMPS.values() or code[i+1][0] in STORE.values())
                                    and all(s not in live[h] for h in edges[i+1])):continue
        # A branch may overwrite d without reading it. Include both arms up
        # to the last live edge and reject independent entries at a join.
        end=i+1
        j=i
        while j<end:
            j+=1
            if j>=len(code) or j in busy or not parents[j] or min(parents[j])<i:break
            k,a,b,o,v,t=code[j]
            if k in (133,149) or k==24 and a in (d,s):break
            # Before any mutation a branch can read either copy.
            if (a==s or (k in STORE.values() or k in LOAD.values() or k&8) and b==s) and not (
                    j==i+1 and (k&~8 in JUMPS.values() or k in STORE.values())):break
            if k in LOAD.values() and b==d:break
            for h in edges[j]:
                if d in live[h]:end=max(end,h)
            if j==end:
                for h in range(i+1,end+1):
                    k,a,b,o,v,t=code[h]
                    if k in (0,24):continue
                    code[h]=(k,s if a==d else a,s if b==d else b,o,v,
                             re.sub(r'\br'+str(d)+r'\b','r'+str(s),t))
                    busy.add(h)
                erase.add(i)
                break


def guarded(c,live,frozen,erase):
    """Fold checked rounding diamonds and dead guarded overflow tests."""
    from .sbpf import Assembler
    rows=c.insns
    labels=set(c.labels.values())
    for i,row in enumerate(rows):
        if i in frozen or i in erase:continue
        if row[0]==191 and i+4<len(rows):
            _,tmp,x,*_=row
            a,b,d=rows[i+1:i+4]
            if (a[:3]==(21,x,0) and not a[4] and c.labels.get(a[3])==i+4
                    and b[:5]==(183,x,0,0,-1) and d[:3]==(63,x,tmp)
                    and tmp!=x and x not in live[i+4]
                    and not any(j in labels|erase|frozen for j in range(i+1,i+4))):
                erase.update(range(i+1,i+4))
        if row[:3]!=(121,2,1) or i+9>=len(rows):continue
        bound,clamp,cap,initial,branch,add,div,copy=rows[i+1:i+9]
        if not (bound[:3]==(37,2,0) and bound[3] in c.failures.values()
                and clamp[:3]==(181,5,0) and c.labels.get(clamp[3])==i+4
                and cap[:5]==(183,5,0,0,clamp[4]) and initial[:5]==(183,4,0,0,1)
                and branch[:3]==(21,2,0) and not branch[4] and c.labels.get(branch[3])==i+9
                and add[:3]==(7,2,0) and div[:3]==(55,2,0) and add[4]+1==div[4]>0
                and copy[:3]==(191,4,2) and 2 not in live[i+9]
                and all(j not in erase|frozen for j in range(i,i+9))
                and all(j==i+4 or j not in labels for j in range(i+1,i+9))
                and sum(c.labels.get(t[3])==i+4 for t in rows if isinstance(t[3],str))==1):continue
        # max(1,ceil(x/d)) = ceil(max(x,1)/d) for positive d.
        a=Assembler()
        a.load(4,1,row[3])
        a.branch('>',4,bound[4],bound[3])
        skip=c.label()
        a.branch('!=',4,0,skip)
        a.const(4,1)
        c.labels[skip]=i+6
        a.alu('+',4,add[4])
        a.alu('/',4,div[4])
        rows[i:i+2]=a.insns[:2]
        rows[i+4:i+8]=a.insns[2:]
        erase.add(i+8)


def fuse_floor_pair(c):
    """Schedule terminal same-denominator floors together across their guards.

    Consume the first minimum before the next call, freeing its preserved
    register. Both failures are the same compact error and neither call writes
    account memory. The first success supplies the second floor mode.
    """
    if getattr(c, 'range_opt', False):
        _floor_pair(c, True)
    _floor_pair(c, False)


def _floor_pair(c, reload_input):
    from .adaptive import pattern
    from .ratio import call
    from .sbpf import Assembler
    # Rematerialization removes the initial spill and reloads the minimum
    # from immutable input bytes. Require an exact match including that load.
    width = 21 if reload_input else 22
    for pc in range(len(c.insns)-width,-1,-1):
        rows=c.insns[pc:pc+width]
        if reload_input:
            if rows[14][:3] != (121,5,1) or rows[4][5] != 'local ratio':
                continue
            saved,temp,left,right=(rows[j][3] for j in (14,6,17,18))
            if not all(type(x)==int for x in (saved,temp,left,right)) or saved<c.fixed:
                continue
        else:
            if rows[0][:3]!=(123,10,5) or rows[5][5]!='local ratio':continue
            saved,temp,left,right=(rows[j][3] for j in (0,7,18,19))
            if not all(type(x)==int for x in (saved,temp,left,right)) or saved==temp:continue
        old,new=Assembler(),Assembler()
        new.unique=c.unique
        for a in (old,new):
            if not reload_input:a.store(10,saved,5)
            for source in (0,8):
                a.mov(2,9)
                a.mov(3,source)
                a.mov(4,6)
                if not source:a.const(5,0)
                call(a,'ratio')
                a.branch('!=',5,0,'error_1')
                if not source:
                    if a is old:a.store(10,temp,0)
                    else:
                        a.branch('<',0,7,'error_1',reg=True)
                        a.mov(7,0)
            if a is old:
                a.mov(9,0)
                a.load(0,10,temp)
            a.load(5,1 if reload_input else 10,saved)
            if a is old:a.branch('<',0,7,'error_1',reg=True)
            a.branch('<',9 if a is old else 0,5,'error_1',reg=True)
            a.store(1,left,0 if a is old else 7)
            a.store(1,right,9 if a is old else 0)
            a.finish(0)
        if all(r[5]==s[5] for r,s in zip(rows,old.insns) if r[0]==133):
            pattern(c,pc,old,new)
