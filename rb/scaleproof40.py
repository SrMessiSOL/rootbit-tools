"""Euclidean certificates for the optional reciprocal and corrected-digit passes."""
from .language import check

LEAF = '375361aaee76c080fef40e7d11d712120a51427bfa7bec7a1bf0775eecd41afc'


def prove():
    import z3 as z
    results=[]
    def obligation(label,conditions,goal):
        solver=z.Solver()
        solver.set(timeout=10000)
        solver.add(*conditions,z.Not(goal))
        check(solver.check()==z.unsat,'unproved scale40 '+label)
        results.append(label)
    M=2**64
    # The Euclidean decomposition of MAX is integral. State the unit gaps
    # explicitly so polynomial certificates over reals suffice.
    a,d,k,r,x,q,t=z.Reals('a d k rem x q t')
    domain=[d>=1,d<=M-1,k>=1,k<=M-1,r>=0,r<=d-1,d*k+r==M-1]
    for width in (42,48):
        threshold=2**(64-width)
        obligation('reciprocal '+str(width),domain+[z.Or(k<=threshold-1,k>=threshold),
                   z.Or(d<=2**width-1,d>=2**width)],(k>=threshold)==(d<2**width))
    obligation('paired cancellation',domain+[a>=0,a<=d,x>=0,x<=M-1,a*x==q*d+t,t>=0,t<d],
               z.And(d*k<M,a*k<M,a*k*x==q*(d*k)+t*k,t*k<d*k,q<M))
    A,P,V=z.Ints('trial product normalized')
    domain=[A>=0,A<M,P>=0,P<M,V>=M//2,V<M,A-P>=-2*V,A-P<V]
    once=((A-P)%M+V)%M
    twice=z.And(A<P,once>=V)
    correction=z.If(A>=P,0,z.If(twice,2,1))
    result=A-P+correction*V
    obligation('wrapped residual',domain,z.And(result>=0,result<V,
               z.If(A>=P,A-P,z.If(twice,(once+V)%M,once))==result))
    obligation('low digit deficit',domain,twice==z.And(A<P,(P-A)%M>V))
    # Bound partial products for the generic literal specialization.
    y,u,v,b=z.Reals('rate partial tail bias')
    obligation('literal product', [x>=0,x<=M-1,d>=1,d<=2**31-1,y>=0,y<=d,
        x==q*d+r,q>=0,r>=0,r<=d-1,z.Or(b==0,b==d-1),r*y+b==u*d+v,
        u>=0,v>=0,v<d],z.And(r*y+b<M,q*y<M,q*y+u<M,x*y+b==(q*y+u)*d+v))
    obligation('literal identity',[x>=0,x<=M-1,d>=1,d<=M-1,z.Or(b==0,b==d-1)],
               z.And(x*d+b<M*M,x*d+b<(x+1)*d,x*d+b>=x*d))
    return results
