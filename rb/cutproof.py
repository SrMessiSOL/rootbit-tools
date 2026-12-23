"""Lift linked ratio block outputs to Euclidean quotient certificates.

All Free Real variables here overapproximate integers. The only wrap rule is
congruence mod M with an integer polynomial witness and a bounded residual.
Division and remainder need certificates that operands are canonical first.
"""
import z3 as z
from .branches import word, summary
from .language import check
from .ratio import B, SCALE, MODES

M=B*B
def bounds(x,limit=M):
    return z.And(x>=0,x<=limit-1)


class Lift:
    def __init__(self, label, names):
        self.name=label
        self.env={v:z.Real(str(v)) for v in names}
        self.pre=[bounds(v) for v in self.env.values()]

    def term(self,t):
        if isinstance(t,int):
            return t
        if t in self.env:
            return self.env[t]
        if z.is_bv_value(t):
            return t.as_long()
        op=t.decl().kind()
        check(op in (z.Z3_OP_BADD,z.Z3_OP_BSUB,z.Z3_OP_BMUL),'unlifted term '+str(t))
        x,y=map(self.term,t.children())
        return {z.Z3_OP_BADD:x+y,z.Z3_OP_BSUB:x-y,z.Z3_OP_BMUL:x*y}[op]

    def prove(self,*goals):
        solver=z.SolverFor('QF_NRA')
        solver.set(timeout=15000)
        solver.add(*self.pre,z.Not(z.And(*goals)))
        result=solver.check()
        check(result==z.unsat,self.name+' '+str(result)+' '+str(goals)[:240])
        self.pre.extend(goals)

    def split(self,x,d):
        n,k=self.term(x),self.term(d)
        self.prove(bounds(n),bounds(k),k>=1)
        q,r=z.FreshReal('quot'),z.FreshReal('rem')
        self.env[z.UDiv(x,d)]=q
        self.env[z.URem(x,d)]=r
        self.pre.extend([n==q*k+r,bounds(q),bounds(r,k)])
        return q,r

    def exact(self,t):
        x=self.term(t)
        self.prove(bounds(x))
        return x


def link(src,init,arms):
    """Consume the very same symbolic edge maps checked against the ELF."""
    if src==0:
        a,b=init[2],init[3]
        check([dest for _,dest,_ in arms]==[144,28],'product control flow')
        bv([],arms[0][0]==(init[4]==0))
        bv([],arms[1][0]==(init[4]!=0))
        for i in (4,5):
            bv([],arms[1][2][i]==init[i])
        c=Lift('product',[a,b])
        x,y=c.term(a),c.term(b)
        c.split(a,B)
        c.split(b,B)
        a0,b0=z.URem(a,B),z.URem(b,B)
        p=a0*b0
        c.split(p,B)
        t=z.UDiv(a,B)*b0+z.UDiv(p,B)
        c.split(t,B)
        u=a0*z.UDiv(b,B)+z.URem(t,B)
        carry,low=c.split(u,B)
        out=arms[1][2]
        hi=c.exact(out[2])
        lo=c.term(out[0])-M*carry
        c.prove(bounds(lo),hi*M+lo==x*y)
    elif src==28:
        # Every expression is at most 129 bits before reduction.
        h,l,d,mode=(init[k] for k in (2,0,4,5))
        big=lambda x:z.ZeroExt(65,x)
        n=big(h)*M+big(l)
        for guard,dest,live in arms:
            bias=z.If(mode==0,0*big(d),z.If(mode==1,big(d)-1,0*big(d)-1))
            under=z.And(mode==2,n==0)
            goal=under if dest==144 else z.And(z.Not(under),
                big(live[2])*M+big(live[0])==n+bias,live[4]==d)
            bv([guard,d!=0,z.ULE(mode,2),z.ULE(n,(M-1)**2)],goal)
    elif src==40:
        h,l,d=(init[k] for k in (2,0,4))
        # A nonzero high word below d is the first radix remainder.
        check([dest for _,dest,_ in arms]==[144,142,59,142],'division control flow')
        conditions=[z.UGE(h,d),z.And(z.ULT(h,d),h==0),
                    z.And(z.ULT(h,d),h!=0,z.UGE(d,B)),
                    z.And(z.ULT(h,d),h!=0,z.ULT(d,B))]
        for (guard,_,_),condition in zip(arms,conditions):
            bv([],guard==condition)
        for i in (0,2,4):
            bv([],arms[2][2][i]==init[i])
        c=Lift('short division',[h,l,d])
        H,L,D=map(c.term,(h,l,d))
        c.pre.extend([D>=1,D<=B-1,H<=D-1])
        c.split(l,B)
        top=h*B+z.UDiv(l,B)
        q,_=c.split(top,d)
        q0,r=c.split(z.URem(l,B)+z.URem(top,d)*B,d)
        c.pre.extend([z.Or(v<=B-1,v>=B) for v in (q,q0)])
        actual=c.exact(arms[3][2][0])
        c.prove(actual*D+r==H*M+L)
        check(z.eq(arms[1][2][0],z.UDiv(l,d)),'single-word quotient')
    elif src==59:
        h,l,d=(init[k] for k in (2,0,4))
        for guard,_,live in arms:
            m=live[6].as_long()
            check(1<=m<=B//2 and m&(m-1)==0,'bad normalization')
            pair=lambda hi,lo:z.Concat(hi,lo)
            bv([guard,z.UGE(d,B),z.ULT(h,d)],
               z.And(z.UGE(live[4],M//2),z.ULT(live[2],live[4]),
                     z.ZeroExt(64,live[4])==z.ZeroExt(64,d)*m,
                     z.ZeroExt(32,pair(live[2],live[0]))==z.ZeroExt(32,pair(h,l))*m))
    elif src==94:
        out=arms[0][2]
        bv([],z.And(out[3]*B+out[4]==init[4],out[6]*B+out[0]==init[0],
                    out[2]==init[2],z.ULT(out[4],B),z.ULT(out[0],B),
                    z.ULT(out[3],B),z.ULT(out[6],B)))
    elif src in (102,123):
        digit(init,arms,src==102)


def bv(pre,goal):
    s=z.SolverFor('QF_BV')
    s.set(timeout=10000)
    s.add(*pre,z.Not(goal))
    check(s.check()==z.unsat,'word link '+str(goal)[:160])


def digit(init,arms,first):
    upper = 7 if 7 in init or 7 in arms[0][2] else 6
    h,l,r,t,a=(init[k] for k in (3,4,2,6 if first else 0,0 if first else upper))
    # Verify the polynomial branch partition is precisely the one decoded.
    # With bounded operands, unsigned carry is equivalent to sum >= M.
    x=z.URem(r,h)*B+t
    y=z.UDiv(r,h)*l
    step_word=h*B
    borrow=z.ULT(x,y)
    carry=z.ULT(x+step_word,step_word)
    second=z.ULT(x+step_word,y-l)
    expected=[z.Not(borrow),z.And(borrow,carry),
              z.And(borrow,z.Not(carry),z.Not(second)),
              z.And(borrow,z.Not(carry),second)]
    check(len(arms)==4,'incomplete corrections')
    for (guard,dest,_),condition in zip(arms,expected):
        check(dest==(123 if first else 142) and z.eq(guard,condition),'digit guard mismatch')
    c=Lift('division digit',[h,l,r,t,a])
    H,L,R,T,A=map(c.term,(h,l,r,t,a))
    D=H*B+L
    c.pre.extend([bounds(H,B),H>=B//2,bounds(L,B),bounds(R,D),bounds(T,B)])
    if not first:
        c.pre.append(A<=M-B)
    q,f=c.split(r,h)
    left=f*B+T
    right=q*L
    step=H*B
    c.pre.append(z.Or(q<=B+1,q>=B+2))
    c.prove(bounds(left),bounds(right),R*B+T==q*D+left-right,
            left-right>=-2*D,left-right<D)
    c.pre.extend([z.Or(q==0,q>=1),z.Or(q<=1,q>=2)])
    # Carry on the first unsigned add suppresses the second decrement.
    guards=[[left>=right],[left<right,left+step>=M],
            [left<right,left+step<M,left+step>=right-L],
            [left<right,left+step<M,left+step<right-L]]
    for count,conditions,(_,_,out) in zip((0,1,1,2),guards,arms):
        saved=c.pre.copy()
        c.pre.extend(conditions)
        residual=left-right+count*D
        c.pre.append(z.Or(residual<=D-1,residual>=D))
        c.prove(bounds(residual,D),q>=count,R*B+T==(q-count)*D+residual)
        c.pre.append(z.Or(q-count<=B-1,q-count>=B))
        c.prove(bounds(q-count,B))
        if first:
            c.prove(c.term(out[2])==residual,c.exact(out[upper])==(q-count)*B,
                    c.term(out[0])==A,c.term(out[3])==H,c.term(out[4])==L)
        else:
            c.prove(c.exact(out[0])==A+q-count)
        c.pre=saved


def contracts():
    """Link the IR summaries to Euclidean division and the square loop."""
    a,b,d=z.BitVecs('contract_a contract_b contract_d',64)
    wide=lambda x:z.ZeroExt(64,x)
    for mode in MODES:
        actual,ok=summary(mode,[a,b,d])
        product=wide(a)*wide(b)
        adjustment={'muldiv':0,'muldiv_up':wide(d)-1,'muldiv_strict':-1}[mode]
        q=z.UDiv(product+adjustment,wide(d))
        valid=z.And(wide(d)!=0,z.Extract(127,64,q)==0)
        if mode=='muldiv_strict':
            valid=z.And(valid,product!=0)
        check(z.eq(actual,z.Extract(63,0,q)) and z.eq(ok,valid),'ratio contract drift')
    actual,ok=summary('pow_scaled',[a,b])
    bv([],ok==z.And(z.ULE(a,SCALE),z.ULE(b,65535)))
    # The scaled-domain invariant discharges all nested failure flags.
    # Unroll exactly the bit decisions proved by the loop ranking lemmas.
    acc=word(SCALE)
    factor=a
    for index in range(16):
        take=summary('muldiv',[acc,factor,word(SCALE)])[0]
        acc=z.If(z.Extract(index,index,b)==1,take,acc)
        factor=summary('muldiv',[factor,factor,word(SCALE)])[0]
    check(z.eq(z.simplify(actual),z.simplify(acc)),'power summary drift')
