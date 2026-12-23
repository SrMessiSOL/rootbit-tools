"""Local proofs for the canonical finance IR and the linked unscaled, inlined grid."""
from hashlib import sha256
from struct import iter_unpack
from .language import check
from .sbpf import elf
from .vault38 import validate as vault

IR = 'e02efffcc3f4895d021aba2a19bfb375e03ba9f76ba2a5dd21e5dde2a2acba7b'
SHORT = '39cdf26407e2ab0f56916adcf557c9299eca4b46b34a605b8bde4645cd8b8975'
WIDE = 'be2ced4d4cd8806da0581175876581492567afe5ae86d81b26c5879382303b6f'


def validate(blob, binary):
    import z3 as z
    check(sha256(blob).hexdigest()==IR, 'different finance IR')
    text = binary[120:]
    check(elf(text)==binary, 'unexpected ELF')
    code = list(iter_unpack('<BBhi',text))
    result = vault(binary)
    u = z.IntSort()
    quotient = z.Function('floor_ratio',u,u,u,u)
    # The two independently pinned callees are summarized by their floor
    # contract. Only zero numerator and nonnegative result are needed.
    def floor(x,y,d):
        return z.If(y==0,0,quotient(x,y,d))

    def prove(path,condition):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(path,z.Not(condition))
        check(solver.check()==z.unsat,'unproved translation obligation')

    # On the long path only, normalize the shared multiplier and divisor
    # with k=floor(MAX/d). Both uses are in floor division, so cancel k.
    # r2 is dead at exit from this pattern. No other use of the scaled
    # values is allowed before the second call.
    scale=[(183,2,0,-1),(63,2,0,0),(47,32,0,0),(47,41,0,0)]
    scaled=False
    from .scaleproof40 import LEAF, prove as scale_proof
    reuse = False
    # Match the entire short/long split including both control edges. Reduce
    # it to the old branch only after proving the reciprocal threshold.
    for i in range(len(code)-24):
        if code[i:i+3] != scale[:2]+[(165,2,12,1<<22)]:
            continue
        check(i>0 and not reuse and code[i-1][0]==121,'unexpected reciprocal entry')
        j=i+15
        bands=code[j]==(21,2,3,1)
        guard=[(21,2,3,1),(53,2,2,1<<16)] if bands else [(21,2,2,1)]
        end=j+len(guard)+2
        check(code[j:end]==guard+scale[2:],'scale guard drift')
        check(code[end:end+5]==[(191,146,0,0),(191,99,0,0),(191,6,0,0),
                                 (191,4,0,0),(183,5,0,0)],'invalid live registers')
        check(end+11<len(code) and code[end+5][:2]==code[end+11][:2]==(133,16) and
              code[end+6]==(123,1,104,0) and code[end+7][:2]==(173,112) and
              code[end+8:end+11]==[(191,146,0,0),(191,131,0,0),(191,100,0,0)],
              'unexpected scaled uses')
        check(all(not (i<pc+1+off<end and pc+1+off>=j and pc!=i+2)
                  for pc,(op,_,off,_) in enumerate(code) if op%8==5 and op not in (133,149)
                  and not j<=pc<end),'foreign scale entry')
        reuse=(i,j,end)
        scale_proof()
    counts = {}
    for selector in (2,6):
        a,b,c,d,e,f,g,h,i = z.Ints('a b c d e f g h i')
        args = (a,b,c,d,e,f,g,h,i)
        data = {10400:z.IntVal(selector),**{10408+8*j:v for j,v in enumerate(args)}}
        domain = z.And(*[z.And(x>=0,x<2**64) for x in args])
        if selector==2:
            p,q = floor(a,d,b),floor(a,b-c,b)
            valid = z.And(b>0,a<=b,c<=b)
        else:
            p,q = floor(a,b,d),floor(a,c,d)
            valid = z.And(a>0,a<=d,p>=e,q>=f)
        pending = [(20,{2:z.IntVal(1)},{},domain)]
        paths = 0
        while pending:
            pc,r,writes,path = pending.pop()
            for _ in range(100):
                op,pair,off,k = code[pc]
                dest,src = pair&15,pair>>4
                pc += 1
                if reuse and pc-1==reuse[0]:
                    prove(path,z.And(r[0]>0,r[0]<2**64,r[9]>=0,r[9]<=r[0]))
                    pending.append((reuse[2],r.copy(),writes.copy(),z.And(path,r[0]>=2**42)))
                    path=z.And(path,r[0]<2**42)
                    scaled=True
                    pc+=2
                elif code[pc-1:pc+3]==scale:
                    check(code[pc+3:pc+8]==[(191,146,0,0),(191,99,0,0),(191,6,0,0),
                                             (191,4,0,0),(183,5,0,0)]
                          and code[pc+9:pc+14]==[(123,1,104,0),code[pc+10],
                              (191,146,0,0),(191,131,0,0),(191,100,0,0)]
                          and code[pc+10][:2]==(173,112)
                          and code[pc+8][:2]==code[pc+14][:2]==(133,16),'scaled call pattern')
                    prove(path,z.And(r[0]>0,r[9]>=0,r[9]<=r[0],r[0]<2**64))
                    scaled=True
                    pc+=3
                    r.pop(2,None)
                elif op==0x79:
                    check(src==1,'bad source')
                    r[dest]=data[off]
                elif op==0xbf:
                    r[dest]=r[src]
                elif op==0xb7:
                    r[dest]=z.IntVal(k)
                elif op==0x87:
                    check((dest,src,off,k)==(8,0,0,0),'unexpected negation')
                    r[8]=(-r[8])%(1<<64)
                elif op==0x0f:
                    check((dest,src,off,k)==(8,0,0,0),'unexpected addition')
                    r[8]=(r[8]+r[0])%(1<<64)
                elif op==0x1f:
                    r[dest]=(r[dest]-r[src])%(1<<64)
                elif op in (0x57,0x77):
                    check(k in (42,21,2097151),'unexpected split')
                    r[dest]=r[dest]%(k+1) if op==0x57 else r[dest]/(1<<k)
                elif op in (0x7a,0x7b):
                    check(dest==1 and off in range(96,144,8),'bad output')
                    writes[off]=r[src] if op==0x7b else z.IntVal(k)
                elif op==5:
                    check(off>=0,'back edge')
                    pc+=off
                elif op in (0x15,0x55,0x25,0x2d,0xad):
                    check(off>=0,'back edge')
                    x,y=r[dest],r[src] if op&8 else k
                    cond=z.simplify({0x15:x==y,0x55:x!=y,0x25:x>y,0x2d:x>y,0xad:x<y}[op])
                    if z.is_true(cond):
                        pc+=off
                    elif not z.is_false(cond):
                        pending.append((pc+off,r.copy(),writes.copy(),z.And(path,cond)))
                        path=z.And(path,z.Not(cond))
                elif op==0x85 and src==1:
                    start=8*(pc+k)
                    if sha256(text[start:start+17*8]).hexdigest()==SHORT:
                        prove(path,z.And(r[0]>0,r[0]<2**42,r[9]<=r[0],
                                         r[3]==r[9]/2**21,r[4]==r[9]%2**21))
                        r[5]=floor(r[9],r[6],r[0])
                        r.pop(2,None)
                        path=z.And(path,r[5]>=0)
                    else:
                        check(sha256(text[start:start+109*8]).hexdigest()==WIDE or
                              (reuse and sha256(text[start:start+105*8]).hexdigest()==LEAF),'unknown ratio leaf')
                        prove(path,z.And(r[4]>0,r[2]<=r[4],r[5]==0))
                        r[0]=floor(r[2],r[3],r[4])
                        for j in (2,3,4):
                            r.pop(j,None)
                        r[5]=z.IntVal(0)
                        path=z.And(path,r[0]>=0)
                elif op==0x95:
                    paths+=1
                    expected=(1,p,q,0,0,0)
                    prove(path,z.And((r[0]==0)==valid,
                          z.Implies(valid,z.And(*[writes.get(96+8*j,-1)==v
                                                 for j,v in enumerate(expected)])),
                          z.Implies(z.Not(valid),r[0]==1)))
                    break
                else:
                    raise ValueError('unexpected instruction at '+str(pc-1))
            else:
                raise ValueError('unfinished execution')
        counts[selector]=paths

    # Read both inlined fee branches from the final ELF, including the
    # thresholds and actual destinations, before proving the simplification.
    for source,target in [(0,9),(5,4)]:
        pattern=[(0xbf,source*16+target,0,0),(0xb5,target,3,10000000),
                 (0x37,target,0,10),(7,target,0,1500000),(5,0,3,0),
                 (0x37,target,0,2),(0xb5,target,1,2500000),(0xb7,target,0,2500000)]
        from .blocks40 import fee_words
        alternative=[pattern[0],*fee_words(target,True)]
        check(sum(code[j:j+8] in (pattern,alternative) for j in range(len(code)))==1,'fee split mismatch')
        if any(code[j:j+8]==alternative for j in range(len(code))):
            from .blocks40 import select_fee
            check(select_fee(),'unverified fee layout')
    n=z.Int('fee')
    low=z.If(n/2<=2500000,n/2,2500000)
    prove(z.And(n>=0,n<=890000000),z.If(n<=10000000,low,n/10+1500000)==
          low+z.If(n>10000000,(n-10000000)/10,0))
    # For the zero-period variant the old price is still in r3. The
    # branch must skip the entire power/price rescale and reach h*h.
    sites=[j for j,ins in enumerate(code) if ins==(0xb7,2,0,10000)
           and code[j+1:j+2]==[(0x1f,0x72,0,0)]]
    check(len(sites)==1,'ambiguous fee power')
    j=sites[0]
    fast=code[j-1][0]==0x15
    direct=code[j+5][:3]==(0x85,16,0)
    if direct:
        entry=j+6+code[j+5][3]
        check(entry>j+16 and code[entry:entry+5]==[
            (24,9,0,-1486618624),(0,0,0,232830643),(191,150,0,0),
            (191,39,0,0),(191,72,0,0)],'unexpected exponent handoff')
        check(code[j+2:j+5]==[(24,3,0,276447232),(0,0,0,23283),(47,50,0,0)],
              'modified power argument')
    span=16 if direct else 17
    if fast:
        check(code[j-1]==(0x15,4,span,0) and
              code[j+span]==(0x79,0x18,10464,0),'unexpected zero-period branch')
        factor=10**18
        prove(z.And(n>=500000,n<=890000000),z.And(
              n*(factor//10**9)<2**64, (n*factor)/factor==n))
    if scaled:
        a,d,k,y,q,rem=z.Reals('scale_a scale_d scale_k scale_y scale_q scale_rem')
        prove(z.And(a>=0,d>=1,d<2**64,a<=d,k>=1,d*k<2**64,
                    a*y==q*d+rem,rem>=0,rem<d),
              z.And(a*k<2**64,(a*k)*y==q*(d*k)+rem*k,rem*k>=0,rem*k<d*k))
    return dict(shared_scaling=scaled,direct_exponent=direct,zero_period_shortcut=fast,ir=IR,elf=sha256(binary).hexdigest(),vault=result,
                pair_terminal_paths=counts,fee_splits=2,
                assumptions=['valid single-account loader after the entry guards',
                             'pinned floor quotient helper contracts and local-call register restoration',
                             'atomic rollback on rejection'])


if __name__ == '__main__':
    import argparse
    import json
    from pathlib import Path
    from .ir import encode
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('binary',type=Path)
    args=parser.parse_args()
    print(json.dumps(validate(encode(args.source.read_text()),args.binary.read_bytes()),indent=2))
