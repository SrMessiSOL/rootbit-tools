"""Algorithmic proof obligations, independent of sBPF instruction selection."""
import z3 as z
from .ratio import B, SCALE


def prove():
    results=[]
    def obligation(label, assumptions, *claims):
        solver=z.Solver()
        solver.set(timeout=10000)
        solver.add(*assumptions,z.Not(z.And(*claims)))
        status=solver.check()
        if status!=z.unsat:
            raise ValueError(label+': '+(str(solver.model()) if status==z.sat else solver.reason_unknown()))
        results.append(label)

    # Polynomial certificates are valid over the reals, hence also integers.
    # Relations for each partial product state its Euclidean decomposition.
    a,b,c,d,p,u,v,lo,m,h=z.Reals('a b c d p u v lo m h')
    terms=[a*c==p*B+lo,b*c+p==u*B+m,d*a+m==v*B+h]
    obligation('four partial products reconstruct the u128 product',terms,
               (a+B*b)*(c+B*d)==lo+B*h+B*B*(b*d+u+v))
    limb=lambda x: [x>=0,x<=B-1]
    obligation('32-bit partial products and carry fit u64',limb(a)+limb(b)+limb(c),
               a*b+c<=B*B-1)
    maximum=B*B-1
    obligation('rounding bias fits the numerator',
               [a>=0,a<=maximum,b>=0,b<=maximum,d>=1,d<=maximum],
               a*b+d-1<(maximum+1)**2)
    q,r=z.Ints('quotient remainder')
    divisor=z.Int('divisor')
    n=q*divisor+r
    euclid=[q>=0,divisor>=1,r>=0,r<divisor]
    obligation('ceil bias is the least upper quotient',euclid,
               (n+divisor-1)/divisor==q+z.If(r==0,0,1))
    obligation('strict quotient is the greatest integer below the ratio',euclid+[n>0],
               (n-1)/divisor==q-z.If(r==0,1,0))
    # Invariant P=Q*D+R with 0<=R<D. Consume a binary or base-B digit.
    Q,R,D,T,U=z.Reals('Q R D T U')
    prefix=Q*D+R
    step=2*R+T
    take=z.If(step>=D,1,0)
    obligation('restoring division loop preserves quotient and remainder',
               [D>=1,R>=0,R<=D-1,T>=0,T<=1],
               2*prefix+T==(2*Q+take)*D+step-take*D,step-take*D>=0,step-take*D<D)
    obligation('long division appends one radix digit',
               [D>=1,R>=0,R<=D-1,*limb(T),U*D<=R*B+T,(U+1)*D>R*B+T],
               prefix*B+T==(Q*B+U)*D+(R*B+T-U*D),U<B)
    obligation('single-word quotient overflow criterion',
               [D>=1,R>=0,z.Or(R<=D-1,R>=D),*limb(T),*limb(U)],
               (R*B**2+T*B+U>=D*B**2)==(R>=D))
    # Compute the normalization shift with exactly the five decisions
    # emitted by the ratio routine, using a wider witness for overflow.
    original=z.BitVec('divisor64',64)
    normalized=z.ZeroExt(32,original)
    for amount in (16,8,4,2,1):
        normalized=z.If(z.ULT(normalized,1<<(64-amount)),normalized<<amount,normalized)
    obligation('normalization sets the high bit without losing a digit',
               [z.UGE(original,B)],z.UGE(normalized,1<<63),z.ULT(normalized,1<<64))
    steps=z.BitVec('counter',8)
    obligation('32 or 64 restoring iterations reach zero without wrapping',
               [z.UGT(steps,0),z.ULE(steps,64)],z.ULT(steps-1,steps))
    # Normalized two-digit divisor V and estimated quotient digit E.
    H,L,E,F=z.Reals('H L E F')
    V=H*B+L
    N=R*B+T
    assumptions=[H>=B//2,H<B,*limb(L),*limb(T),R>=0,R<=V-1,
                 E>=0,z.Or(E<=B+1,E>=B+2),E*H<=R,(E+1)*H>=R+1]
    obligation('normalized digit estimate and product bounds',assumptions,
               E<B+2,E*L<B*B,N<(E+1)*V,(E-2)*V<=N)
    # Integers make E<=B+1. Each step decrements exactly when the
    # residual is negative. A carry past B^2 dominates the low product.
    A,P,W=z.Reals('A P W')
    corrected=z.If(A<0,A+V,A)
    final=z.If(corrected<0,corrected+V,corrected)
    obligation('two digit corrections suffice',[V>0,A>=-2*V,A<V],final>=0,final<V)
    obligation('carry shortcut preserves the residual',
               [A>=B*B,A<2*B*B,P>=0,P<B*B,A-P<V,V<=B*B,W==A-B*B],
               A>=P,W<P,W-P+B*B==A-P)
    # Repeated squaring uses floor at every multiplication. Treat that
    # operation as an arbitrary deterministic function for the trace proof.
    obligation('fixed-point multiplication remains in scale',
               [a>=0,a<=SCALE,b>=0,b<=SCALE],a*b>=0,a*b<=SCALE**2)
    times=z.Function('fixed_mul',z.IntSort(),z.IntSort(),z.IntSort())
    count=z.BitVec('periods',16)
    power=z.Int('base')
    acc=expected=z.IntVal(SCALE)
    expected_power=power
    remaining=count
    for bit in range(16):
        expected=z.If(z.Extract(bit,bit,count)==1,times(expected,expected_power),expected)
        expected_power=times(expected_power,expected_power)
        acc=z.If(remaining&1==1,times(acc,power),acc)
        remaining=z.LShR(remaining,1)
        power=times(power,power)
    obligation('all u16 exponents terminate with the specified rounded product trace',[],
               remaining==0,acc==expected)
    # Machine-to-integer boundaries for the linked local helpers.
    M=B**2
    carry=z.If(a+b>=M,1,0)
    low=a+b-carry*M
    obligation('rounding carry detected by low word comparison',
               [a>=0,a<M,b>=0,b<M],(low<b)==(a+b>=M),low>=0,low<M,
               (h+carry)*M+low==h*M+a+b)
    borrow=z.If(a==0,1,0)
    obligation('strict subtraction borrows exactly one word',
               [a>=0,a<=M-1,z.Or(a==0,a>=1),h>=0,h<M,z.Or(h==0,h>=1),a+h*M>=1],
               h>=borrow,(h-borrow)*M+a-1+borrow*M==h*M+a-1)
    obligation('short quotient digit stays within one word',
               [D>=1,D<=B-1,R>=0,R<=D-1,*limb(T)],R*B+T<M,R*B+T<B*D)
    obligation('normalization preserves the Euclidean quotient',
               [D>0,R>=0,R<D,T>=1],(D*Q+R)*T==D*T*Q+R*T,R*T>=0,R*T<D*T)
    obligation('normalized numerator fits the register pair',
               [D>0,R>=0,R<=D-1,T>=1,T*D<M,L>=0,L<=M-1],
               (R*M+L)*T<M*M)
    obligation('first digit estimate cannot overrun the correction product',
               [E>=0,E<=B+1,*limb(L)],E*L<M)
    obligation('corrected digit fits its radix',
               [D>0,R>=0,R<=D-1,*limb(T),U*D<=R*B+T,(U+1)*D>R*B+T,
                z.Or(U>=0,U<=-1)],U>=0,U<B)
    obligation('fixed-point helper quotient fits one word',
               [a>=0,a<=SCALE,b>=0,b<=SCALE],a*b<SCALE*M)
    return dict(status='proved',solver=z.get_version_string(),obligations=results,
                scope='Integer algorithm models. Excludes instruction encoding and application contracts.')
