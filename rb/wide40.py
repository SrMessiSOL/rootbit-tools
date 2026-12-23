"""Translation validation by symbolic cuts for the 109-slot floor/ceil leaf."""
from struct import iter_unpack
from .language import check


def certify(binary):
    import z3 as z
    from .range40 import linked
    report=linked(binary)
    start=report['wide_pc']
    code=list(iter_unpack('<BBhi',binary[120:]))[start:start+109]
    covered=set()
    B=1<<32
    word=lambda x:z.BitVecVal(x,64)
    div,mod=z.UDiv,z.URem
    def same(x,y):
        if z.is_true(z.simplify(x==y,sort_sums=True)):return
        solver=z.Solver()
        solver.set(timeout=12000)
        solver.add(x!=y)
        check(solver.check()==z.unsat,"wide cut expression mismatch")
    def expect(i,op,p,target=None):
        check(code[i]==(op,p,0 if target is None else target-i-1,0),'wide control '+str(i))
        covered.add(i)
    def run(lo,hi,r):
        for i in range(lo,hi):
            op,p,t,k=code[i]
            d,s=p&15,p>>4
            check(t==0 and d not in (1,10),'wide memory or pointer change')
            covered.add(i)
            if op==24:
                check(i==0 and code[1]==(0,0,0,1),'wide radix')
                r[d]=word(B+k)
                covered.add(1)
            elif i==1:continue
            elif op==191:r[d]=r[s]
            elif op==188:r[d]=r[s] & (B-1)
            elif op==183:r[d]=word(k)
            else:
                arg=r[s] if op&8 else word(k)
                r[d]={7:lambda:r[d]+arg,23:lambda:r[d]-arg,
                      39:lambda:r[d]*arg,55:lambda:div(r[d],arg),
                      87:lambda:r[d]&arg,103:lambda:r[d]<<arg,
                      119:lambda:z.LShR(r[d],arg),151:lambda:mod(r[d],arg)}[op&247]()
        return r
    x,y,d,h,l,m=z.BitVecs('x y divisor upper lower round',64)
    r=run(0,16,{2:x,3:y,4:d,5:m})
    u,v=div(x,B),mod(x,B)
    a,b=div(y,B),mod(y,B)
    cross=u*b+div(v*b,B)
    same(r[0],x*y)
    same(r[6],cross+v*a)
    same(r[7],cross)
    same(r[2],u*a)
    same(r[9],B)
    expect(16,61,0x76,18)
    for carry in (0,1):
        out=run(17 if carry else 18,20,r.copy())
        same(out[2],u*a+carry*B+div(v*a+cross,B))
        same(out[4],d)
        same(out[5],m)
    expect(20,21,5,26)
    r=run(21,24,{0:l,2:h,4:d})
    same(r[3],d-1)
    same(r[0],l+(d-1))
    expect(24,61,0x30,26)
    same(run(25,26,r)[2],h+1)
    expect(26,61,0x42,107)
    expect(27,197,4,64)
    expect(28,61,0x92,58)
    expect(29,85,2,32)
    same(run(30,31,{0:l,4:d})[0],div(l,d))
    expect(31,149,0)
    same(run(32,34,{4:d})[3],z.LShR(d,48))
    expect(34,85,3,58)
    # Append the upper 32 bits, then two 16-bit digits.
    prefix=(h<<32)+z.LShR(l,32)
    middle=(mod(prefix,d)<<16)+z.LShR(l&(B-1),16)
    last=(mod(middle,d)<<16)+(l&65535)
    q=((div(prefix,d)<<16)+div(middle,d))<<16
    same(run(35,57,{2:h,0:l,4:d})[0],q+div(last,d))
    expect(57,149,0)
    # Back edge only while the doubled divisor is signed-positive.
    r=run(58,59,{2:h,0:l,4:d})
    expect(59,117,0,61)
    for carry in (0,1):
        out=run(60 if carry else 61,63,r.copy())
        same(out[2],h+h+carry)
        same(out[0],l+l)
        same(out[4],d+d)
    expect(63,101,4,58)
    r=run(64,71,{0:l,2:h,4:d,9:word(B)})
    for j,term in {3:div(d,B),4:mod(d,B),6:div(l,B),0:mod(l,B),
                   9:word(B)*div(d,B),2:h}.items():same(r[j],term)
    # Check both quotient digits, including every correction and carry exit.
    H,L,T,P=z.BitVecs('dh dl next_digit first_digit',64)
    for first,i,j,dst in [(True,71,87,7),(False,89,103,5)]:
        r=run(i,i+7,{3:H,4:L,2:h,9:H*B,6:T,0:T,7:P})
        estimate=div(h,H)
        trial=(mod(h,H)<<32)+T
        same(r[dst],estimate)
        same(r[2],trial)
        same(r[8],estimate*L)
        expect(i+7,61,0x82,j)
        expect(i+11,173,0x92,j)
        expect(i+12,61,0x82,j)
        for correction in range(3):
            out=r.copy()
            if correction:run(i+8,i+11,out)
            if correction==2:run(i+13,j,out)
            digit=estimate-correction
            same(out[dst],digit)
            if first:
                run(87,89,out)
                same(out[2],trial+correction*(H*B)-digit*L)
                same(out[7],digit<<32)
            else:
                run(103,106,out)
                same(out[0],P+digit)
                same(out[5],0)
    expect(106,149,0)
    same(run(107,108,{})[5],1)
    expect(108,149,0)
    check(covered==set(range(109)),'unvisited helper instruction')
    report.update(wide_slots=len(covered),scope='Symbolic register cuts and branch targets for the pinned leaf with separate Euclidean arithmetic lemmas. Assumes unsigned inputs, nonzero divisor, floor or ceiling mode, sBPF local-call semantics.')
    return report
