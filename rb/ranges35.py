"""Promote nonoverlapping 8-byte spills using connected live ranges."""
from .sbpf import Assembler, LOAD


def promote(c, live, edges, frozen, erase):
    code = c.insns
    slots = {o for op,d,s,o,_,_ in code if op == 123 and d == 10 and o < 0}
    reserved = {}
    for slot in sorted(slots):
        # One vertex per instruction boundary where the slot is live.
        neighbors = {i:set() for i in live if slot in live[i]}
        for i, children in enumerate(edges):
            if i in neighbors:
                for j in children:
                    if j in neighbors:
                        neighbors[i].add(j)
                        neighbors[j].add(i)
        stores = {}
        for i,(op,d,s,o,_,_) in enumerate(code):
            if op == 123 and d == 10 and o == slot and i not in erase:
                stores[i+1] = i
        while neighbors:
            todo = [next(iter(neighbors))]
            region = set()
            while todo:
                i = todo.pop()
                if i in neighbors:
                    region.add(i)
                    todo.extend(neighbors.pop(i))
            writes = [stores[j] for j in region if j in stores]
            if not writes or 0 in region or frozen.intersection(region) or frozen.intersection(writes):
                continue
            choices = {0,2,3,4,5,6,7,8,9}
            reads = []
            for i in region:
                op,d,s,o,_,_ = code[i]
                choices.difference_update(live[i])
                choices.difference_update(reserved.get(i, ()))
                if op == 121 and s == 10 and o == slot:
                    reads.append(i)
                if any(j in region for j in edges[i]):
                    if op == 133:
                        choices.difference_update(range(6))
                    if op in LOAD.values() or op == 24 or op & 7 == 7:
                        choices.discard(d)
            if not choices or not reads:
                continue
            def benefit(reg):
                return sum(code[i][1] == reg for i in reads) + sum(code[i][2] == reg for i in writes)
            r = max(sorted(choices), key=benefit)
            for i in region:
                reserved.setdefault(i,set()).add(r)
            for i in reads + writes:
                a = Assembler()
                if i in reads:
                    a.mov(code[i][1],r)
                else:
                    a.mov(r,code[i][2])
                if a.insns:
                    code[i] = a.insns[0]
                else:
                    erase.add(i)


def retarget(c, live, frozen):
    """Compute a dying temporary directly in the destination of a final copy."""
    import re
    from .sbpf import JUMPS, STORE
    code = c.insns
    entries = set(c.labels.values())
    busy = set(frozen)
    skip = set()
    for i,(op,d,s,*_) in enumerate(code):
        if (op != 191 or i in busy or i in entries or s in live[i+1]
                or 1 in (s,d) or 10 in (s,d) or s == d):
            continue
        for j in range(i-1, max(-1,i-24), -1):
            k,a,b,o,_,_ = code[j]
            if j in busy or j+1 in entries or k in (5,133,149):
                break
            if k & ~8 in JUMPS.values() and o not in c.failures.values():
                break
            if k == 0:
                continue
            if a == d or (k in STORE.values() or k in LOAD.values() or k&8) and b == d:
                break
            if a != s or k not in (183,191,24,*LOAD.values()):
                continue
            if k == 191 and b == s:
                break
            for h in range(j,i):
                k,a,b,o,v,t = code[h]
                if k == 0:
                    continue
                code[h] = (k,d if a==s else a,d if h>j and b==s and
                           (k in STORE.values() or k in LOAD.values() or k&8) else b,o,v,
                           re.sub(r'\br'+str(s)+r'\b','r'+str(d),t))
            busy.update(range(j,i+1))
            skip.add(i)
            break
    return skip


def simplify(c, frozen):
    """Local value numbering. Track allowed comparison outcomes on fallthrough."""
    from .sbpf import ALU, JUMPS, STORE
    code = c.insns
    labels = set(c.labels.values())
    skip = set()
    # Bits mean less, equal, greater for the unsigned operands.
    masks = {165:1,21:2,37:4,181:3,53:6,85:5}
    reg = {}
    facts = {}
    values = {}
    def identity(key):
        return values.setdefault(key,len(values))
    def get(r):
        if r not in reg:
            reg[r] = identity(('initial',r))
        return reg[r]
    for i,(op,d,s,o,k,t) in enumerate(code):
        if i in labels or i in frozen or op in (5,133,149):
            reg.clear()
            facts.clear()
            values.clear()
        if i in frozen or op in (5,133,149,0):
            continue
        base = op & ~8
        if base in JUMPS.values():
            lhs = get(d)
            rhs = get(s) if op&8 else identity(('literal',k))
            mask = masks[base]
            if lhs > rhs:
                lhs, rhs = rhs, lhs
                mask = (mask & 1)<<2 | (mask & 2) | (mask>>2)
            old = facts.get((lhs,rhs),2 if lhs==rhs else 7)
            if not old & mask:
                skip.add(i)
            facts[lhs,rhs] = old & ~mask
            continue
        if op in STORE.values():
            if d == 10:
                reg[o] = get(s)
            continue
        if op == 191:
            value = get(s)
        elif op == 183:
            value = identity(('literal',k))
        elif op == 121 and s == 10:
            value = get(o)
        elif base in ALU.values():
            rhs = get(s) if op&8 else identity(('literal',k))
            value = identity((base,get(d),rhs))
            src = next((r for r in range(10) if r!=1 and reg.get(r)==value),None)
            if src is not None:
                if src == d:
                    skip.add(i)
                else:
                    a = Assembler()
                    a.mov(d,src)
                    code[i] = a.insns[0]
        else:
            value = identity(('fresh',i))
        reg[d] = value
    return skip
