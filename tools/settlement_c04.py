"""Conditional translation checks for swap and liquidity terminal states."""
from collections import Counter
import z3 as z
from rb.language import check


def settlements(code,prove):
    counts = Counter()
    for op in (3,4,5):
        a,b,c,d,e,f,g,h,i = args = z.BitVecs('a b c d e f g h i',64)
        val = lambda x:z.BitVecVal(x,64)
        data = dict(zip(range(10400,10480,8),[val(op),*args]))
        x,y = a+c,b+d
        fee,share,back,gross,output = z.BitVecs('fee share back gross output',64)
        amount = e if op==3 else output
        net = amount-fee
        le,lt = z.ULE,z.ULT
        u,v,ca,cb = z.BitVecs('u v ca cb',64)
        bad1,bad2 = z.Bools('bad1 bad2')
        first = z.If(c==0,val(-1),u)
        minted = z.If(z.Or(d==0,lt(first,v)),first,v)
        if op==5:
            # Abstract successful floors and their rounded-up inverse.
            domain = z.And(z.Implies(c==0,ca==0),z.Implies(d==0,cb==0),
                z.Implies(z.And(c!=0,minted==u,le(c,e)),ca==a),
                z.Implies(z.And(d!=0,minted==v,le(d,e)),cb==b))
            valid = z.And(e!=0,z.Or(c!=0,d!=0),z.Or(c==0,z.Not(bad1)),
                          z.Or(d==0,z.Not(bad2)),minted!=0,le(f,minted))
            expected = [1,minted,ca,cb,0,0]
        else:
            domain = z.And(le(share,fee),le(back,fee-share))
            common = z.And(le(500000,f),le(f,890000000),le(g,10000),
                           le(a,x),le(b,y),x!=0,y!=0,lt(fee,amount))
            if op==3:
                valid = z.And(common,le(x,x+net),gross!=0,lt(gross,b),le(a+net,a+net+back))
                expected = [1,gross,a+net+back,b-gross,fee-share-back,share]
            else:
                valid = z.And(common,le(x,x+e),lt(output,b),le(b-output,b-output+back))
                expected = [1,net,a+e,b-output+back,fee-share-back,share]
        pending = [(20,{2:val(1)},{},domain)]
        while pending:
            pc,r,writes,path = pending.pop()
            while True:
                # The fixed fee and reinvest blocks are checked separately.
                if pc==330:
                    prove('fee arguments',path,z.And(r[3]==amount,r[5]==f))
                    r[5],r[4]=fee,share
                    pc=353
                if pc==358:
                    prove('reinvest arguments',path,z.And(r[5]==fee-share,r[4]==g))
                    r[2]=back
                    pc=366
                opcode,p,off,k=code[pc]
                dst,src=p&15,p>>4
                if opcode==121:
                    r[dst]=data[off]
                elif opcode==191:
                    r[dst]=r[src]
                elif opcode==183:
                    r[dst]=val(k)
                elif opcode in (122,123):
                    writes[off]=r[src] if opcode==123 else val(k)
                elif opcode==15:
                    r[dst]+=r[src]
                elif opcode==31:
                    r[dst]-=r[src]
                elif opcode==5:
                    check(off>=0,'back edge')
                    pc+=off
                elif opcode==133:
                    if pc in (118,125):
                        prove('minimum delivered to ceiling',path,r[2]==minted)
                        if pc==118:
                            prove('left minimum',path,z.Or(c==0,le(minted,u)))
                        else:
                            prove('right minimum',path,z.Or(d==0,le(minted,v)))
                    r={j:t for j,t in r.items() if j>=6}
                    r[0]={93:u,100:v,118:ca,125:cb,324:output,379:gross}[pc]
                    r[5]=z.If({93:bad1,100:bad2}.get(pc,False),val(1),val(0))
                elif opcode==149:
                    counts[op]+=1
                    match=z.And(*[writes.get(96+8*j,val(-1))==x for j,x in enumerate(expected)])
                    prove('terminal '+str(op),path,z.And(r[0]==z.If(valid,val(0),val(1)),
                                                          z.Implies(valid,match)))
                    break
                else:
                    lhs,rhs=r[dst],r[src] if opcode&8 else val(k)
                    branch=z.simplify({21:lhs==rhs,85:lhs!=rhs,37:lt(rhs,lhs),53:le(rhs,lhs),
                                       165:lt(lhs,rhs),181:le(lhs,rhs)}[opcode&247])
                    check(off>=0,'back edge')
                    if not z.is_false(branch):
                        pending.append((pc+off+1,r.copy(),writes.copy(),z.And(path,branch)))
                    if z.is_true(branch):
                        break
                    path=z.And(path,z.Not(branch))
                pc+=1
    return dict(counts)


def splits(code,prove):
    # Match the exact linked split-product formulas. Registers r5 and r4
    # receive independent ceilings, r2 receives the floor reinvestment.
    s=10**9
    fees=[(191,48,0),(55,0,s),(191,50,0),(151,2,s),(191,39,0),
          (47,87,0),(7,7,s-1),(55,7,s),(47,5,0),(15,117,0),
          (47,66,0),(7,2,s-1),(55,2,s),(47,4,0),(15,36,0)]
    reinvest=[(191,82,0),(55,2,10000),(191,80,0),(151,0,10000),
              (47,66,0),(47,64,0),(55,0,10000),(15,2,0)]
    for pc,pattern in [(338,fees),(358,reinvest)]:
        check(code[pc:pc+len(pattern)]==[(o,p,0,k) for o,p,k in pattern],'split product drift')
    f=z.Int('fee_rate')
    rate=z.If(f>10000000,f/10+1500000,z.If(f/2>2500000,2500000,f/2))
    prove('share rate',z.And(f>=500000,f<=890000000),z.And(rate>=0,rate<=f,f<s))
    x,q,r,y,t,u=z.Reals('amount quotient remainder rate partial tail')
    for scale,bias in [(s,s-1),(10000,0)]:
        domain=z.And(x>=0,x<=2**64-1,y>=0,y<=scale,q>=0,r>=0,r<=scale-1,
                     x==q*scale+r,r*y+bias==t*scale+u,t>=0,u>=0,u<=scale-1)
        # q*y+t is integral in the machine, so a strict gap below x+1 suffices.
        prove('split product',domain,z.And(r*y+bias<2**64,q*y<2**64,
              x*y+bias==(q*y+t)*scale+u,q*y+t<x+1))
    amount,low,high,share,fee=z.Reals('amount low high share fee')
    prove('ceil monotonicity',z.And(amount>=0,low<=high,(share-1)*s<amount*low,
          amount*high<=fee*s),share<fee+1)
