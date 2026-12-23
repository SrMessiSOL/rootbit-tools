"""Group symbolic paths by output, then check guards for each output group."""
import hashlib
from functools import lru_cache
import z3 as z
from . import branches as b
from .language import check


def tighten(guard,limits):
    pending=[guard]
    while pending:
        t=pending.pop()
        if z.is_and(t):
            pending.extend(t.children())
            continue
        if z.is_not(t):
            t=t.arg(0)
            if t.decl().kind()!=z.Z3_OP_UGT:continue
        elif t.decl().kind() not in (z.Z3_OP_ULEQ,z.Z3_OP_ULT):continue
        x,y=t.children()
        limits[x]=min(limits.get(x,b.MASK),y.as_long() if z.is_bv_value(y) else limits.get(y,b.MASK))


@lru_cache(None)
def ratio_lemma(d, maximum, bias):
    """If x=q*d+r, rounding x*y/d gives q*y + floor((r*y+bias)/d)."""
    check(0<d<=b.MASK and maximum<=d and bias in (0,d-1),'ratio domain')
    q,r,y,t=z.Ints('whole remainder multiplier tail')
    s=z.Solver()
    s.set(timeout=15000)
    s.add(q>=0,r>=0,r<d,q*d+r<=b.MASK,y>=0,y<=maximum,t>=0,
          t*d<=r*y+bias,r*y+bias<(t+1)*d)
    product=(q*d+r)*y+bias
    result=q*y+t
    for claim in (q*y<=q*d,r*y<=r*d,r*y+bias<=b.MASK,t<=r,
                  result<=b.MASK,result*d<=product,product<(result+1)*d):
        s.push()
        s.add(z.Not(z.simplify(claim,som=True)))
        check(s.check()==z.unsat,'ratio decomposition inconclusive')
        s.pop()
        s.add(claim)


def bounded_ratio(name,args,cap,limits):
    if name not in ('muldiv','muldiv_up') or not z.is_bv_value(args[2]):return
    x,y,d=args
    scale=d.as_long()
    if not scale:return
    if scale==10**18 and name=='muldiv' and cap(x)<=10**9 and cap(y)<=scale:
        # Two floors with positive divisors compose to a single floor.
        x,y,d=y,x,b.word(10**9)
    elif cap(y)>scale:return
    bias=d.as_long()-1 if name=='muldiv_up' else 0
    if (d.as_long()-1)*cap(y)+bias>b.MASK:return
    ratio_lemma(d.as_long(),cap(y),bias)
    result=z.UDiv(x,d)*y+z.UDiv(z.URem(x,d)*y+bias,d)
    if scale!=d.as_long():result=z.UDiv(result,d)
    limits[result]=min(b.MASK,(cap(x)*cap(y)+scale-1)//scale)
    return result


def norm(x):
    return b.canonical_words(z.simplify(x,sort_sums=True,som=True))


def power(x,n):
    sort=z.BitVecSort(64)
    return z.Function('fixed_power',sort,sort,sort)(norm(x),norm(n)),z.And(z.ULE(x,10**18),z.ULE(n,65535))


def discharge(goal):
    # Consistent over-approximation of the same unsigned terms on both sides.
    seen={}
    def lift(t):
        if t in seen:return seen[t]
        kind=t.decl().kind()
        if kind in (z.Z3_OP_BUDIV_I,z.Z3_OP_BUREM_I,z.Z3_OP_BUDIV,z.Z3_OP_BUREM) or (
                kind==z.Z3_OP_BMUL and not any(z.is_bv_value(a) for a in t.children())):
            v=z.FreshConst(t.sort())
        elif t.num_args():v=t.decl()(*(lift(a) for a in t.children()))
        else:v=t
        seen[t]=v
        return v
    s=z.Solver()
    s.set(timeout=15000)
    s.add(lift(z.simplify(goal)))
    return s.check()


def validate(program,binary,operation,targets):
    code,mem,env,widths,fields=b._fixed_abi(program,binary,operation)
    paths=b.reference(program,env,widths,True,True,True,False,False,True,tracking=True)
    actual=list(b.execute(code,mem,fields,dict(targets,abstract_power=True)))
    groups={}
    for i,source in enumerate((paths,actual)):
        for state,g in source:
            guard=norm(g)
            if z.is_false(guard):continue
            key=tuple(norm(state[loc if i else name]) for loc,name in fields.items())
            bounds=[] if i else [z.ULE(norm(x),v) for x,v in state[None].items() if v<b.MASK]
            groups.setdefault(key,([],[]))[i].append((guard,bounds))
    check(groups,'no output groups')
    queries=0
    for pair in groups.values():
        for i in (0,1):
            # The path-local bounds are consequences of the IR guard only.
            # Never strengthen the consequent or constrain a machine path.
            lhs=z.Or(*(z.And(g,*bounds) for g,bounds in pair[i]))
            rhs=z.Or(*(g for g,_ in pair[1-i]))
            if not pair[i]:continue
            queries+=1
            check(discharge(z.And(lhs,z.Not(rhs)))==z.unsat,
                  f'operation {operation} direction {i} inconclusive or mismatch')
    return dict(operation=operation,status='proved',ir_paths=len(paths),
                machine_paths=len(actual),output_groups=len(groups),solver_queries=queries,
                elf_sha256=hashlib.sha256(binary).hexdigest())
