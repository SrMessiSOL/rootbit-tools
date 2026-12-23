"""Register reuse in checked scalar expressions at the end of a path."""
import ast
from .opt import bounds
from .sbpf import LOAD, JUMPS
from .schedule import compact


def remainder(n):
    # a - (a / b) * b cannot underflow, and the product fits for b > 0.
    if (isinstance(n,ast.BinOp) and isinstance(n.op,ast.Sub)
            and isinstance(n.right,ast.BinOp) and isinstance(n.right.op,ast.Mult)
            and isinstance(n.right.left,ast.BinOp) and isinstance(n.right.left.op,ast.Div)):
        a,b=n.left,n.right.right
        div=n.right.left
        if (isinstance(a,ast.Name) and isinstance(b,ast.Name)
                and ast.dump(a)==ast.dump(div.left) and ast.dump(b)==ast.dump(div.right)):
            return ast.BinOp(a,ast.Mod(),b)
    return n


def terminal(c):
    # Falling through an end or jumping over an else must reach accept.
    depth=0
    for _,row in c.p.body[c.body_index+1:]:
        if row[0]=='else' and not depth:depth=1
        elif row[0]=='if' and depth:depth+=1
        elif row[0]=='end':depth=max(depth-1,0)
        elif not depth:return row[0]=='accept'
    return False


def emit(c,n,ops):
    """Clobber a source only after its last use in this expression."""
    n=remainder(n)
    if not bounds(n,c.facts) or not terminal(c):return None
    if any(t.id not in c.pinned for t in ast.walk(n) if isinstance(t,ast.Name)):return None
    start=len(c.insns)
    def regs(expr):
        return {c.pinned[t.id] for t in ast.walk(expr) if isinstance(t,ast.Name)}
    def temp(keep):
        return next(r for r in (2,3,4,5,6,7,8,9,0) if r not in keep)
    def visit(node,keep):
        if isinstance(node,ast.Name):return c.pinned[node.id]
        if isinstance(node,ast.Constant):
            dst=temp(keep)
            c.const(dst,node.value)
            return dst
        op=ops[type(node.op)]
        left,right=node.left,node.right
        # Preserve the left argument while computing the right subtree.
        immediate=isinstance(right,ast.Constant) and right.value<2**31
        rhs=right.value if immediate else visit(right,keep|regs(left))
        lhs=visit(left,keep if immediate else keep|{rhs})
        if lhs in keep:
            if not immediate and op in ('+','*','&','|','^') and rhs not in keep:
                lhs,rhs=rhs,lhs
            else:
                dst=temp(keep|{rhs})
                c.mov(dst,lhs)
                lhs=dst
        c.alu(op,lhs,rhs,reg=not immediate)
        return lhs
    try:return visit(n,set())
    except (StopIteration,KeyError):
        del c.insns[start:]
        return None


def forward(c):
    # Reuse a just-checked account field in a pinned let binding.
    targets=set(c.labels.values())
    skip=set()
    for i in range(2,len(c.insns)):
        prev,branch,cur=c.insns[i-2:i+1]
        if (cur[0] in LOAD.values() and cur[2]==1 and prev[0]==cur[0]
                and prev[2:5]==cur[2:5] and prev[1]==branch[1]==2
                and branch[0] in JUMPS.values() and cur[1] in c.pinned.values()
                and cur[1]!=2 and not targets.intersection((i-1,i))
                and branch[3] in c.failures.values()):
            # Load straight into the destination, if the old scratch value dies.
            if not c.sections or i+1 not in {pc for _,pc in c.sections}:continue
            c.insns[i-2]=cur
            op,d,s,off,imm,text=branch
            c.insns[i-1]=(op,cur[1],s,off,imm,text.replace('r2 ',f'r{cur[1]} '))
            skip.add(i)
    compact(c,skip)


def guarded_sub(c,n):
    """A dominating unsigned compare proves subtraction cannot underflow."""
    if not isinstance(n,ast.BinOp) or not isinstance(n.op,ast.Sub):return None
    i=c.body_index
    prev=c.p.body[i-1][1]
    if prev[0]=='else' and terminal(c):
        depth=0
        for _,row in reversed(c.p.body[:i-1]):
            if row[0]=='end':depth+=1
            if row[0]=='if':
                if depth:
                    depth-=1
                    continue
                test=row[1]
                if (isinstance(test.ops[0],(ast.Gt,ast.GtE)) and
                        isinstance(n.left,ast.Name) and isinstance(n.right,ast.Name)
                        and ast.dump(n.left)==ast.dump(test.comparators[0])
                        and ast.dump(n.right)==ast.dump(test.left)
                        and n.left.id in c.pinned and n.right.id in c.pinned):
                    r=c.pinned[n.left.id]
                    c.alu('-',r,c.pinned[n.right.id],reg=True)
                    return r
                break
    if prev[0]!='if':return None
    test=prev[1]
    if not isinstance(test.ops[0],(ast.GtE,ast.Gt)):return None
    if (ast.dump(test.left)!=ast.dump(n.left) or
            ast.dump(test.comparators[0])!=ast.dump(n.right)):return None
    if not c.insns or not c.blocks:return None
    op,d,s,target,_,_=c.insns[-1]
    if op not in (0xad,0xbd) or target!=c.blocks[-1][0] or not terminal(c):return None
    c.alu('-',d,s,reg=True)
    return d


def tails(c):
    """Hash-cons terminal instruction suffixes of a forward CFG."""
    if c.repeat_bounds:return
    code=c.insns
    end=len(code)
    # link() appends a two-slot success epilogue at end.
    aliases={end:end}
    seen={(0xb7,0,0,0,0,end+1):end}
    for pc in reversed(range(end)):
        op,d,s,off,imm,_=code[pc]
        if op==5:
            aliases[pc]=aliases[c.labels[off]]
        elif op==0x95:
            aliases[pc]=end+1
        elif op in (0,0x18) or isinstance(off,str):
            aliases[pc]=pc
        else:
            key=(op,d,s,off,imm,aliases[pc+1])
            aliases[pc]=seen.setdefault(key,pc)
    # Preserve the final return's original exit. Every other duplicate is
    # bypassed at incoming branch targets or reached via a fallthrough jump.
    for name,target in list(c.labels.items()):
        if aliases[target]<=end:c.labels[name]=aliases[target]
    shared={t for i,t in aliases.items() if t!=i}
    skip=set()
    for pc,(op,d,s,off,imm,_) in enumerate(code):
        # Keep the return adjacent to a shared store on hot joins.
        if (pc and aliases[pc]==end and code[pc-1][0] in (0x73,0x7b)
                and aliases[pc-1]==pc-1
                and pc-1 in shared):
            continue
        if aliases[pc]!=pc and aliases[pc]<=end:
            target=aliases[pc]
            name=c.label()
            c.labels[name]=target
            code[pc]=(5,0,0,name,0,'ja '+name)
    reachable={0}
    for pc,(op,d,s,off,imm,_) in enumerate(code):
        if pc not in reachable:
            skip.add(pc)
            continue
        if isinstance(off,str) and off in c.labels:reachable.add(c.labels[off])
        if op not in (5,0x95):reachable.add(pc+1)
    next_pc=end
    for pc in reversed(range(end)):
        if pc in skip:continue
        op,_,_,off,_,_=code[pc]
        if op==5 and c.labels[off]==next_pc:skip.add(pc)
        else:next_pc=pc
    compact(c,skip)


def dead_copies(c):
    """Use a dead source in place of a scratch register in a terminal compare."""
    from .sbpf import ALU, STORE
    code=c.insns
    targets=set(c.labels.values())
    # Both arms must end in an immediate assignment, store and return.
    def constant_arm(pc):
        if pc+1>=len(code):return False
        move,store=code[pc:pc+2]
        if not (move[0]==0xb7 and store[0] in STORE.values() and
                store[1]==1 and store[2]==move[1]):return False
        pc+=2
        if pc<len(code) and code[pc][0]==5:pc=c.labels[code[pc][3]]
        return pc==len(code) or (pc+1<len(code) and code[pc][:5]==(0xb7,0,0,0,0)
                                 and code[pc+1][0]==0x95)
    skip=set()
    for i in range(4,len(code)):
        op,d,s,label,imm,text=code[i]
        if op-8 not in JUMPS.values() or (d,s)!=(2,3) or label not in c.labels:continue
        if not (constant_arm(i+1) and constant_arm(c.labels[label])):continue
        a,b,x,y=code[i-4:i]
        if targets.intersection(range(i-3,i+1)):continue
        if (a[:2]!=(0xbf,2) or x[:2]!=(0xbf,3) or
                b[0]&~8 not in ALU.values() or b[1]!=2 or
                y[0] not in ALU.values() or y[1]!=3 or
                a[2] in (1,2,3,10,x[2]) or x[2] in (1,2,3,10)
                or (b[0]&8 and b[2]==2)):continue
        skip.update((i-4,i-2))
        for pos,reg in ((i-3,a[2]),(i-1,x[2])):
            k,old,r,o,v,t=code[pos]
            code[pos]=(k,reg,r,o,v,t.replace(f'r{old} ',f'r{reg} ',1))
        code[i]=(op,a[2],x[2],label,imm,text.replace('r2 ',f'r{a[2]} ').replace('r3 ',f'r{x[2]} '))
    compact(c,skip)
