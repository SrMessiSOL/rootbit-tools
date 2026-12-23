"""One-step normalization for a nonzero high limb and 2^32 <= d < 2^63."""


def normalize(c):
    # k=floor(MAX/d) fits in 32 bits. 2^63 <= d*k <= MAX.
    # hi*k + high(lo*k) fits because the original dividend < d*2^64.
    c.const(3,-1)
    c.alu('/',3,4,reg=True)
    c.alu('*',4,3,reg=True)
    c.alu('*',2,3,reg=True)
    c.emit(0xbc,6,0,text='mov32 r6, r0')
    c.alu('*',6,3,reg=True)
    c.alu('/',6,9,reg=True)
    c.mov(7,0)
    c.alu('/',7,9,reg=True)
    c.alu('*',7,3,reg=True)
    c.alu('+',7,6,reg=True)
    c.alu('/',7,9,reg=True)
    c.alu('+',2,7,reg=True)
    c.alu('*',0,3,reg=True)


def prove():
    """Euclidean certificates with explicit radix and register bounds."""
    import z3 as z
    from .wideproof import prove as wide
    report=wide()
    proved=report['obligations']
    def obligation(label, assumptions, *claims):
        solver=z.Solver()
        solver.set(timeout=15000)
        solver.add(*assumptions,z.Not(z.And(*claims)))
        if solver.check()!=z.unsat:
            raise ValueError('inconclusive division certificate '+label)
        proved.append(label)

    # Over real relaxations, use explicit unit gaps from Euclidean division.
    B=2**32
    M=B*B
    A=2**21
    d,k,h,l,x,y,u,v,q,r,t,w=z.Reals('d k h l x y u v q r t w')
    obligation('scaled divisor normalized and exact',
               [d>=B,d<=M//2-1,k*d<=M-1,k*d+d>=M],
               k>=1,k<B,k*d>=M//2)
    obligation('low product limbs fit',
               [k>=1,k<=B-1,x>=0,x<=B-1,y>=0,y<=B-1,u>=0,u<=B-1],
               k*x<M,k*y+u<M)
    obligation('high product with low carry reconstructs scaled dividend',
               [l==x*B+y,y*k==B*u+v,x*k+u==B*q+r],
               (h*M+l)*k==(h*k+q)*M+B*r+v)
    # In shortFloor, multiplier a=x*A+y, numerator n=q*d+r.
    # x*r=u*d+v, v*A+y*r=t*d+w.  Both divisions round down.
    a=x*A+y
    n=q*d+r
    obligation('short leaf decomposition',
               [x*r==u*d+v,v*A+y*r==t*d+w],
               a*n==(q*a+u*A+t)*d+w)
    obligation('short leaf intermediates fit',
               [d>=1,d<A*A,r>=0,r<d,v>=0,v<d,x>=0,x<A,y>=0,y<A],
               x*r<M,v*A+y*r<M)
    obligation('short leaf final sum fits',
               [d>=1,a>=0,a<=d,n>=0,n<M,w>=0,w<d,
                a*n==(q*a+u*A+t)*d+w],q*a+u*A+t<M)
    for bits,limit in [(32,32),(16,48)]:
        radix=1<<bits
        obligation('append '+str(bits)+'-bit limb without wrap',
                   [d>=1,d<=2**limit-1,r>=0,r<=d-1,x>=0,x<=radix-1],
                   r*radix+x<M,r*radix+x<d*radix)
    obligation('short first digit after high-limb check',
               [h>=0,h<=B-1,h<=d-1,x>=0,x<=B-1],h*B+x<M,h*B+x<d*B)
    obligation('doubling loop step preserves quotient and cannot overflow',
               [d>=1,d<M//2,h>=0,h<=d-1,l>=0,l<M],
               2*d<M,2*(h*M+l)<2*d*M)
    report['scope']='Arithmetic lemmas for Euclidean helper contracts, independent of code generation'
    return report


def linked(binary):
    """Bind the selected short leaf to the split formula and verify wide cuts."""
    from hashlib import sha256
    from struct import iter_unpack
    import z3 as z
    from .translation40 import SHORT,WIDE
    from .language import check
    from .sbpf import elf
    from .helperproof import product_bounds,quotient_bounds
    from .cutproof import contracts
    text=binary[120:]
    check(elf(text)==binary,'bad finance ELF')
    code=list(iter_unpack('<BBhi',text))
    leaves={i+1+k for i,(op,p,_,k) in enumerate(code) if op==133 and p==16}
    def locate(n,pin):
        match=[i for i in leaves if i>=0 and sha256(text[8*i:8*(i+n)]).hexdigest()==pin]
        check(len(match)==1,'division helper mismatch')
        return match[0]
    short=locate(17,SHORT)
    wide=locate(109,WIDE)
    # Compare the linked leaf's exact register expression with the
    # Euclidean decomposition in prove(). The call site establishes
    # r3 = a >> 21 and r4 = a mod 2^21 in translation40.
    a,d,n,x,y=z.BitVecs('a d n x y',64)
    r={9:a,0:d,6:n,3:x,4:y}
    for op,p,off,k in code[short:short+16]:
        i,j=p&15,p>>4
        check(off==0,'short leaf control flow')
        if op==191:r[i]=r[j]
        elif op==103:r[i]=r[i]<<k
        elif op==47:r[i]=r[i]*r[j]
        elif op==15:r[i]=r[i]+r[j]
        elif op==63:r[i]=z.UDiv(r[i],r[j])
        elif op==159:r[i]=z.URem(r[i],r[j])
        else:raise ValueError('unexpected paired leaf instruction')
    u=x*z.URem(n,d)
    expected=(z.UDiv(u,d)<<21)+z.UDiv(z.URem(n,d)*y+(z.URem(u,d)<<21),d)+z.UDiv(n,d)*a
    check(z.is_true(z.simplify(r[5]==expected)),'short division expression mismatch')
    contracts()
    product_bounds()
    quotient_bounds()
    report=prove()
    report.update(elf=sha256(binary).hexdigest(),short_pc=short,wide_pc=wide,
                  scope='Linked short expression, pinned wide implementation, IR contracts and arithmetic lemmas. Wide control flow is not proved instruction by instruction.')
    return report
