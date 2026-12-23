"""Arithmetic cut rules for the two linked routines in the fixed finance ABI.

Each obligation has free inputs. Proving its negation unsatisfiable checks
all inputs, including every admissible quotient/remainder witness. Polynomial
goals use a real relaxation, with unit gaps wherever discreteness matters.
"""
import z3 as z
from .ratio import MODES, SCALE, B
from .language import check

M=B*B


def arithmetic():
    check((B,SCALE)==(1<<32,10**18) and MODES==dict(muldiv=0,muldiv_up=1,muldiv_strict=2),
          'arithmetic ABI mismatch')
    proved=[]

    def vc(name,pre,*post):
        solver=z.Solver()
        solver.set(timeout=20000)
        solver.add(*pre,z.Not(z.And(*post)))
        result=solver.check()
        check(result==z.unsat,name+': '+(str(solver.model()) if result==z.sat else str(result)))
        proved.append(name)

    def bounded(x,limit=M):
        return z.And(x>=0,x<=limit-1)

    def split(n,d,q,r):
        return z.And(n==q*d+r,q>=0,bounded(r,d))

    a,b,c,d,p0,p1,t0,t1,u0,u1=z.Reals('a b c d p0 p1 t0 t1 u0 u1')
    # a,b are low/high digits of the first factor, c,d of the second.
    x,y=a+B*b,c+B*d
    prod=[*(bounded(v,B) for v in (a,b,c,d,p0,p1,t0,t1,u0,u1)),
          split(a*c,B,p1,p0),split(b*c+p1,B,t1,t0),split(a*d+t0,B,u1,u0)]
    hi,lo=b*d+t1+u1,p0+B*u0
    vc('product to rounding',prod,bounded(hi),bounded(lo),x*y==hi*M+lo,
       p0+B*(a*d+t0)==lo+u1*M)
    h,l,D=z.Reals('high low divisor')
    n=h*M+l
    pre=[bounded(h),bounded(l),D>=1,D<=M-1,z.Or(l+D-1>=M,l+D-1<=M-1),z.Or(h==M-1,h<=M-2),n<=(M-1)**2]
    carry=z.If(l+D-1>=M,1,0)
    up=l+D-1-M*carry
    vc('ceiling to divide',pre,bounded(h+carry),bounded(up),
       (up<D-1)==(carry==1),(h+carry)*M+up==n+D-1)
    vc('strict low to divide',pre+[l>=1],bounded(l-1),h*M+l-1==n-1)
    vc('strict borrow to divide',pre+[l==0,h>=1],bounded(h-1),(h-1)*M+M-1==n-1)
    vc('strict rejects zero',pre,(n==0)==z.And(h==0,l==0))
    vc('division overflow partition',[bounded(h),bounded(l),D>=1,D<M,z.Or(h<D,h>=D),
       z.Or(h<=D-1,h>=D)],(n>=D*M)==(h>=D))
    q,r=z.Reals('q r')
    vc('one-word fast path',[bounded(l),D>=1,split(l,D,q,r)],q<M)
    # Normalization multiplies both words by m. top reads the high
    # part of the low word. (M/m) is exact on the 32 power-of-two paths.
    m,top,tail=z.Reals('factor top tail')
    vc('normalized pair',[bounded(h),bounded(l),1<=D,D<M,h<=D-1,
       m>=1,m*D<=M-1,split(l*m,M,top,tail)],
       bounded(h*m+top),(h*m+top)*M+tail==n*m)
    for shift in range(32):
        k=1<<shift
        vc(f'shift {shift}',[bounded(l),split(l,M//k,top,tail)],
           bounded(tail*k),split(l*k,M,top,tail*k))
    # Ordinary and corrected radix digits both implement split(R*B+T,D).
    R,T,H,L,E,F=z.Reals('R T H L E F')
    V=H*B+L
    N=R*B+T
    vc('small divisor digit',[D>=1,D<=B-1,bounded(R,D),bounded(T,B),split(N,D,q,r)],
       bounded(N),q<B)
    digit=[H>=B//2,bounded(H,B),bounded(L,B),bounded(T,B),bounded(R,V),
           split(R,H,E,F),z.Or(E<=B+1,E>=B+2)]
    left=F*B+T
    right=E*L
    delta=left-right
    vc('digit estimate',digit,bounded(left),bounded(right),E<=B+1,
       N==E*V+delta,delta>=-2*V,delta<V)
    # Each decrement adds V to the signed residual. Once the unsigned
    # addition carries, the residual is nonnegative and a second test
    # would be wrong. The final subtraction is modulo M.
    A,P=z.Reals('left right')
    step=H*B
    base=[H>=B//2,bounded(H,B),bounded(L,B),bounded(A),bounded(P),
          A-P>=-2*V,A-P<V,P==E*L,E>=0,z.Or(E==0,E>=1),z.Or(E<=1,E>=2)]
    for label,count,guards in [
        ('exact',0,[A>=P]),
        ('carry',1,[A<P,A+step>=M]),
        ('one',1,[A<P,A+step<M,A+step>=P-L]),
        ('two',2,[A<P,A+step<M,A+step<P-L])]:
        after=A-P+count*V
        vc('correct '+label,base+guards,E>=count,bounded(P-count*L),
           after>=0,after<V,after<M,(E-count)*V+after==E*V+A-P)
    vc('carry detection',[bounded(A),bounded(H,B),A+step>=M],A+step-M<step)
    vc('corrected digit range',[bounded(R,V),bounded(T,B),V>=1,
       N==q*V+r,r>=0,r<V,z.Or(q<=-1,q>=0)],q>=0,q<B)
    # Two applications, including the residue passed between digits.
    U,Q1,Q0,r1,r0=z.Reals('U Q1 Q0 r1 r0')
    vc('two-digit composition',[D>=1,bounded(Q1,B),bounded(Q0,B),
       split(R*B+T,D,Q1,r1),split(r1*B+U,D,Q0,r0)],
       bounded(Q1*B+Q0),split(R*M+T*B+U,D,Q1*B+Q0,r0))
    vc('unscale quotient',[D>=1,m>=1,q>=0,n*m==D*m*q+r,r>=0,r<D*m],
       q*D<=n,n<(q+1)*D)
    vc('nested floor product returns in scale',
       [0<=a,a<=SCALE,0<=b,b<=SCALE,split(a*b,SCALE,q,r)],q<=SCALE,q<M)
    # The scaled product contract is closed under the back edge. The
    # separate trace lemma quantifies over the entire 16-bit domain.
    e=z.BitVec('exponent',64)
    rest=e
    for i in range(16):
        vc(f'power bit {i}',[z.ULE(e,65535)],
           (rest&1)==z.ZeroExt(63,z.Extract(i,i,e)),
           z.Or(rest==0,z.ULT(z.UDiv(rest,2),rest)))
        rest=z.UDiv(rest,2)
    vc('power terminates',[z.ULE(e,65535)],rest==0)
    return proved
