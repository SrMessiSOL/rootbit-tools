"""Arithmetic bridge from the pinned register cuts to the limb invariants."""
import z3 as z


def bridge(prove):
    B=2**32
    M=B*B
    # PCs 598..617. u is the cross-term already in r7, v is the other
    # partial product. The code compares the wrapped sum with r7.
    u,v,h=z.Ints('cross partial high')
    total=u+v
    wrapped=total%M
    carry=z.If(wrapped<u,1,0)
    prove('cross carry',z.And(u>=0,u<M,v>=0,v<M,h>=0,h*B+total<M*B),
          z.And(wrapped/B+carry*B==total/B,h+wrapped/B+carry*B<M))
    # PCs 618..626. Addition of d-1 is conditional on ceil mode.
    hi,lo,d,bias=z.Ints('hi lo divisor bias')
    low=(lo+bias)%M
    upper=hi+z.If(low<bias,1,0)
    numerator=hi*M+lo+bias
    prove('overflow exit',z.And(hi>=0,hi<M,lo>=0,lo<M,d>0,d<M,
          z.Or(bias==0,bias==d-1),numerator<M*M),
          z.And(upper<M,upper*M+low==numerator,(upper>=d)==(numerator>=M*d)))
    # Slots 625..632 admit direct, 32/16/16, normalization or digit paths.
    direct=z.And(d<M//2,hi<B,hi==0)
    split=z.And(d<M//2,hi<B,hi!=0,d<2**48)
    loop=z.And(d<M//2,z.Or(hi>=B,z.And(hi!=0,d>=2**48)))
    prove('dispatch',z.And(hi>=0,hi<d,d<M),
          z.Sum([z.If(g,1,0) for g in (direct,split,loop,d>=M//2)])==1)
    # Trial E=floor(R/H), A=(R mod H)*B+T and P=E*L, twice.
    H,L,R,T,E,F=z.Reals('H L R T E F')
    D=H*B+L
    A=F*B+T
    P=E*L
    prove('trial lift',z.And(H>=B//2,H<=B-1,L>=0,L<=B-1,
          R>=0,R<=D-1,T>=0,T<=B-1,E>=0,E<=B+1,R==E*H+F,F>=0,F<=H-1),
          z.And(A>=0,A<M,P>=0,P<M,R*B+T==E*D+A-P,A-P>=-2*D,A-P<D))
    # At a second decrement the low product remains nonnegative. The last
    # digit needs only its corrected quotient, not the final residual store.
    e,p,l=z.Ints('estimate product limb')
    prove('safe decrement',z.And(e>=0,l>=0,l<B,p==e*l,p<M),
          z.And(z.Implies(e>=1,p-l>=0),z.Implies(e>=2,p-2*l>=0)))
    # PCs 60..63 shared scaling before paired calls, k=floor(MAX/d).
    a,d,k,r,n=z.Reals('multiplier divisor scale scale_rem numerator')
    prove('paired fits',z.And(0<=a,a<=d,1<=d,d<=M-1,k>=0,r>=0,r<=d-1,
          M-1==k*d+r,n>=0,n<=M-1),z.And(k>0,k*d<=M-1,k*a<=M-1,a*n<d*M))
