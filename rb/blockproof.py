"""Unsigned arithmetic facts for individual tuned arithmetic blocks."""
import z3 as z


def prove():
    results=[]
    def verify(label,premises,*claims):
        s=z.Solver()
        s.set(timeout=15000)
        s.add(*premises,z.Not(z.And(*claims)))
        if s.check()!=z.unsat:raise ValueError('unproved block '+label)
        results.append(label)
    m=2**64-1
    units,price,sigs=z.Ints('units price signatures')
    product=units*price
    verify('budget product',[units>=0,units<=1400000,price>=0,price<=13176245766935],
           product<=m)
    verify('budget rounding',[product>=0,product<=m-999999],
           product+999999<=m,(product+999999)/1000000*1000000>=product,
           (product+999999)/1000000*1000000<product+1000000)
    tip=z.Int('tip')
    total=tip+sigs*5000
    low=total%(m+1)
    verify('budget saturation',[sigs>=1,sigs<=65535,tip>=0,tip<=m],
           z.If(low<sigs*5000,m,low)==z.If(total>m,m,total))
    a,b,c,d,e,f,g,h,i=z.Ints('a b c d e f g h i')
    pre=[a>=1,a<=12,b>=0,b<=16320,c>=0,c<=16320,d>=0,d<=16320,e>=0,e<=64,
         f>=0,f<=m,g>=0,g<=1400000,h>=0,h<=67108864,i>=0,i<=m]
    pages=z.If(h==0,1,(h+32767)/32768)
    cost=a*720+b*2400+c*6690+d*4800+e*300+z.If(f<=65535,f,65535)/4+g+pages*8
    bonus=(a+b+c+d)*2500
    reward=z.If(i>m-bonus,i-(m-bonus)-1,i+bonus)
    capped=z.If(reward>2**40-1,2**40-1,reward)
    verify('priority cost and page bounds',pre,pages>=1,pages<=2048,cost>=0,cost+1<=m)
    verify('priority wrapping and cap',pre,bonus<=m,reward==(i+bonus)%(m+1),
           capped>=0,capped*1000000<=m)
    return results
