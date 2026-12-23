"""Replay selector 10 directly from the pinned finance ELF, without entry r0 assumptions."""
from struct import iter_unpack
from .language import check
from .sbpf import elf


def validate(binary):
    import z3 as z
    check(binary == elf(binary[120:]), 'unexpected ELF header')
    code = list(iter_unpack('<BBhi',binary[120:]))
    args = z.Ints('a b c d e f g h i')
    data = {10400:z.IntVal(10), **{10408+8*j:v for j,v in enumerate(args)}}
    # A successful loader provides fixed sizes and four equal owner/program words.
    data.update({0:z.IntVal(1),10:z.IntVal(1),88:z.IntVal(48),
                 10392:z.IntVal(80)})
    for j in range(4):
        data[48+8*j]=data[10480+8*j]=z.Int('owner'+str(j))
    outputs,checks,regs={},[],{}
    groups = dict(loader=0, inputs=0, dispatch=0, guards=0, subtract=0, stores=0, result=0)
    pc=0
    for steps in range(1,100):
        op,pair,offset,k=code[pc]
        if pc<20:
            group='loader'
        else:
            group={0x79:'inputs',0x15:'dispatch',0xad:'guards',0x1f:'subtract',
                   0x7a:'stores',0x7b:'stores',0xb7:'result',0x95:'result'}.get(op)
            check(group is not None,'unexpected vault instruction class')
        groups[group]+=1
        d,s=pair&15,pair>>4
        pc+=1
        if op in (0x79,0x71):
            check(s==1 and d!=1 and (op==0x71)==(offset==10),'bad load')
            regs[d]=data[offset]
        elif op in (0x55,0x5d,0xad):
            target=pc+offset
            check(code[target:target+2]==[(0xb7,0,0,1),(0x95,0,0,0)],'bad error return')
            if op==0xad:
                checks.append(regs[d]>=regs[s])
            else:
                check(z.is_true(z.simplify(regs[d]==(k if op==0x55 else regs[s]))),'invalid entry')
        elif op==0x15:
            check(k==10 and z.is_true(z.simplify(regs[d]==k)),'bad selector')
            pc+=offset
        elif op==0x1f:
            check(d!=1,'modified pointer')
            regs[d]=(regs[d]-regs[s]) % (1<<64)
        elif op in (0x7a,0x7b):
            check(d==1 and offset in range(96,144,8),'unexpected write')
            outputs[offset]=regs[s] if op==0x7b else z.IntVal(k)
        elif op==0xb7 and d==0:
            regs[0]=z.IntVal(k)
        elif op==0x95:
            break
        else:
            raise ValueError('unrecognized vault instruction')
    else:
        raise ValueError('missing exit')
    check(len(outputs)==6 and len(checks)==6,'incomplete vault path')
    # Compare modular machine arithmetic with exact, unbounded integer sums.
    a,b,c,d,e,f,g,h,_=args
    valid=z.And(a>=b+c+d,e>=f+g+h)
    expected=[1,a-b-c-d,e-f-g-h,0,0,0]
    stored=z.And(regs[0]==0,*[outputs[96+8*j]==value for j,value in enumerate(expected)])
    solver=z.Solver()
    solver.set(timeout=5000)
    for x in args:
        solver.add(x>=0,x<1<<64)
    solver.add(z.Or(valid!=z.And(*checks),z.And(valid,z.Not(stored))))
    check(solver.check()==z.unsat,'vault equivalence failed or inconclusive')
    return dict(status='proved',selector=10,success_instructions=steps, instruction_counts=groups,
                scope='Valid single-account loader image, arbitrary u64 inputs, guards, six writes and explicit success')


def compare_checked_sums():
    """Compare accumulating liabilities against subtracting each liability."""
    import z3 as z
    balance,x,y,w=z.Ints('balance x y w')
    limit=1<<64
    first=(x+y)%limit
    total=(first+w)%limit
    accepted=z.And(first>=x,total>=first,balance>=total)
    solver=z.Solver()
    solver.set(timeout=5000)
    for value in (balance,x,y,w):
        solver.add(value>=0,value<limit)
    solver.add(z.Or(accepted!=(balance>=x+y+w),
                    z.And(accepted,(balance-total)%limit!=balance-x-y-w)))
    check(solver.check()==z.unsat,'checked sums equivalence inconclusive')
    # Static costs per side. The same argument applies to both balances.
    return dict(status='proved',sum_adds=2,overflow_guards=2,
                balance_guards=1,final_subtract=1,checked_subtract_cost=6)
