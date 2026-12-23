"""Composition checks for the pinned 4.0-dev6 financial ELF."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys
import z3 as z

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from rb.ir import encode
from rb.language import check
from rb.translation40 import validate
from rb.wide40 import certify
from tools.normalize_c04 import prove as normalize

B = 2**32
M = B**2


def theorem(name,domain,claim):
    # Terminal paths use only fixed-width values. Isolate their bit-blasting
    # from the order of earlier integer proofs in the regression process.
    if name.startswith('terminal '):
        ctx = z.Context()
        solver = z.SolverFor('QF_BV',ctx=ctx)
        domain,claim = domain.translate(ctx),claim.translate(ctx)
        # Z3 counts wall time, including contention during large replays.
        # A timeout still fails the proof just like every other unknown.
        solver.set(timeout=60000)
    else:
        solver = z.Solver()
        solver.set(timeout=10000)
    solver.add(domain,z.Not(claim))
    status = solver.check()
    if status != z.unsat:
        raise ValueError((name,solver.model() if status==z.sat else solver.reason_unknown()))


def digits():
    # R*B+T = E*D + A-P. E is the trial digit, A the trial
    # numerator, P=E*L. Bounds follow from wideproof.prove.
    A,P,H,L = z.Ints('trial product upper lower')
    V = H+L
    domain = z.And(H>=M//2,H<=M-B,L>=0,L<B,A>=0,A<M,P>=0,P<M,
                   A-P>=-2*V,A-P<V)
    # Slot 676 or 694: JGE trial,product. After the first decrement
    # JLT updated_trial,high detects carry before comparing again.
    first = A<P
    wrapped = (A+H)%M
    carry = wrapped<H
    second = z.And(first,z.Not(carry),wrapped<P-L)
    count = z.If(first,1,0)+z.If(second,1,0)
    remainder = A-P+count*V
    theorem('carry shortcut',domain,carry==(A+H>=M))
    theorem('second branch',domain,second==(A-P+V<0))
    theorem('canonical residue',domain,z.And(remainder>=0,remainder<V,
            ((A+count*H)%M-(P-count*L))%M==remainder))
    e,n = z.Ints('estimate numerator')
    theorem('digit and subtract bounds',z.And(domain,e>=0,e<=B+1,n>=0,n<B*V,
            n==e*V+A-P),z.And(e>=count,e-count<B,n==(e-count)*V+remainder))
    # Join the two digit contracts including the first residual in r2.
    h,x,y,d,q1,q2,r1,r2 = z.Reals('h x y d q1 q2 r1 r2')
    theorem('compose quotient',z.And(h*B+x==q1*d+r1,r1*B+y==q2*d+r2,
            q1>=0,q1<=B-1,q2>=0,q2<=B-1,d>0,r2>=0,r2<d),
            z.And(h*M+x*B+y==(q1*B+q2)*d+r2,q1*B+q2<M))
    # The shortcut at 633 consumes 32/16/16 bits instead.
    a,b,c,u,v,w = z.Reals('a b c u v w')
    theorem('compose short wide path',z.And(h*B+x==u*d+r1,r1*65536+a==v*d+r2,
            r2*65536+b==w*d+c,d>0,c>=0,c<d,u>=0,u<=B-1,v>=0,v<=65535,w>=0,w<=65535),
            z.And(h*M+x*B+a*65536+b==((u*65536+v)*65536+w)*d+c,
                  (u*65536+v)*65536+w<M))


def callers(code):
    # Pair sites 52/58 and 69/75 are checked separately by translation40.
    targets = {i:i+k+1 for i,(op,p,_,k) in enumerate(code)
               if (op,p)==(133,16) and i+k+1 in (598,717)}
    check(targets=={52:717,58:717,**dict.fromkeys([69,75,93,100,118,125,324,379],598)},
          'unexpected ratio call graph')
    paths = Counter()
    # Symbolically follow selectors 3,4,5 through their final ratio call.
    # Overapproximate fee arithmetic only where its result is allowed to
    # be arbitrary. Keep the exact checked sum that constructs each divisor.
    for selector in (3,4,5):
        args = z.BitVecs('a b c d e f g h i',64)
        a,b,c,d,e,f,g,h,i = args
        data = dict(zip(range(10400,10480,8),[z.BitVecVal(selector,64),*args]))
        pending = [(20,{},z.BoolVal(True))]
        while pending:
            pc,r,path = pending.pop()
            while pc not in (551,549,547,127,380,387):
                if pc==330:
                    # Net after fees is an arbitrary u64 for this check.
                    check(selector in (3,4),'fee path')
                    if selector==4:
                        break
                    r={8:r[8],6:r[6],3:z.BitVec('net',64)}
                    pc=374
                op,p,off,k=code[pc]
                dest,src=p&15,p>>4
                if op==121:
                    check(src==1,'input pointer')
                    r[dest]=data[off]
                elif op==191:
                    r[dest]=r[src]
                elif op==183:
                    r[dest]=z.BitVecVal(k,64)
                elif op in (122,123):
                    check(dest==1 and 96<=off<=136,'unexpected store')
                elif op==15:
                    r[dest]=r[dest]+r[src]
                elif op==5:
                    check(off>=0,'back edge')
                    pc+=off
                elif op==133:
                    mode=int(pc in (118,125))
                    den=r[4]
                    expected={93:c,100:d,118:e,125:e,324:a+c+e,379:a+c+r[3]}[pc]
                    goal=[den!=0,r[5]==mode,den==expected]
                    if pc in (324,379):
                        goal.extend([z.ULE(r[3],den),r[2]==b+d])
                    if pc in (93,100):
                        goal.extend([r[3]==e,r[2]==(a if pc==93 else b)])
                        check(code[pc+1]==(85,5,551-pc-2,0),'missing overflow check')
                    if mode:
                        goal.extend([r[2]==r[9],r[3]==(c if pc==118 else d)])
                    theorem('call '+str(pc),path,z.And(*goal))
                    paths[pc]+=1
                    r={j:v for j,v in r.items() if j>=6}
                    r[0]=z.BitVec('result'+str(pc),64)
                    r[5]=z.BitVecVal(0,64) if mode else z.BitVec('error'+str(pc),64)
                else:
                    x,y=r[dest],r[src] if op&8 else z.BitVecVal(k,64)
                    cond={21:x==y,85:x!=y,37:z.UGT(x,y),53:z.UGE(x,y),
                          165:z.ULT(x,y),181:z.ULE(x,y)}[op&247]
                    check(off>=0,'unexpected loop')
                    cond=z.simplify(cond)
                    if not z.is_false(cond):
                        pending.append((pc+off+1,r.copy(),z.And(path,cond)))
                    if z.is_true(cond):
                        break
                    path=z.And(path,z.Not(cond))
                pc+=1
    check(set(paths)=={93,100,118,125,324,379},'incomplete caller coverage')
    return dict(targets=targets,additional_paths=dict(paths))


def liquidity():
    # floor(A*E/C) >= minted implies ceil(minted*C/E) <= A.
    a,e,c,m,q,r = z.Reals('amount supply reserve minted floor residual')
    theorem('liquidity ceiling bound',z.And(a>=0,a<=M-1,e>=1,c>=0,m>=0,m<=M-1,
            z.Or(c==0,z.And(c>=1,m<=q,a*e==q*c+r,r>=0,r<c))),
            z.And(m*c<=a*e,m*c+e-1<M*e))
    theorem('exact copy when limiting reserve <= supply',
            z.And(e>=1,c>=1,c<=e,a*e==m*c+r,r>=0,r<c),
            z.And((a-1)*e<m*c,m*c<=a*e))


def prove(image):
    norm=normalize(image)
    linked=certify(image)
    pairs=validate(encode((ROOT/'bench38/finance.root').read_text()),image)
    check(linked['elf']==pairs['elf']==norm['elf'],'proof inputs differ')
    from tools.bridge_c04 import bridge
    bridge(theorem)
    digits()
    liquidity()
    graph=callers(list(struct.iter_unpack('<BBhi',image[120:])))
    from tools.settlement_c04 import settlements, splits
    splits(list(struct.iter_unpack("<BBhi",image[120:])),theorem)
    terminals=settlements(list(struct.iter_unpack("<BBhi",image[120:])),theorem)
    return dict(elf=norm['elf'],ir=pairs['ir'],solver=z.get_version_string(),
                wide_slots=linked['wide_slots'],normalization=len(norm['obligations']),
                settlements=terminals,pair_paths=pairs['pair_terminal_paths'],calls=graph,
                scope='Conditional helper composition and caller preconditions. See reports/c04.')


if __name__=='__main__':
    print(json.dumps(prove(Path(sys.argv[1]).read_bytes()),indent=2,sort_keys=True))
