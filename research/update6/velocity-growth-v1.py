"""Velocity v1: heavier upper tail and bounded training, synthetic sensitivity only."""
from random import Random
from statistics import mean
import json
def clamp(v,lo,hi):return max(lo,min(hi,v))
def generate(i,policy):
    r=Random(f'velocity-v1:{i}')
    z=r.gauss(0,1);u=r.random()
    peak=151.5+4.5*z
    if policy=='expanded':
        peak+= (5 if u<.09 else 0) + (4 if u<.012 else 0) - .498
    peak=clamp(peak,132,170)
    return peak,r.randint(23,29),r.uniform(.55,1.15),r.uniform(.25,.65),r.uniform(.2,.9),r.random()
def path(p,plan):
    peak,ap,g,d,s,u=p;gain=0;injury=0;out={}
    for age in range(18,41):
        natural=peak-max(0,ap-age)*g-max(0,age-ap)*d
        if age>18:
            if plan=='velocity':
                gain=min(3.5,gain+(.65 if age<=ap else .18 if age<=32 else 0))
            elif plan=='breakout':
                gain=min(7,gain+(.65 if age<=ap else .18 if age<=32 else 0)+(3.5 if age==22 and u<.03 else 0))
            elif plan=='injury':
                injury=3 if age==27 else max(0,injury-.6)
            if age>32:gain=max(0,gain-.12)
        out[age]=clamp(natural+gain-injury,120,170)
    return out
def probe(n=50000):
    out={}
    for policy in ('baseline','expanded'):
        ps=[generate(i,policy) for i in range(n)]
        out[policy]={}
        for plan in ('natural','velocity','breakout','injury'):
            paths=[path(p,plan) for p in ps]
            out[policy][plan]={str(age):dict(mean=round(mean(x[age] for x in paths),3),ge160=sum(x[age]>=160 for x in paths),ge165=sum(x[age]>=165 for x in paths),ge170=sum(x[age]>=170 for x in paths)) for age in (18,26,30,40)}
            out[policy][plan]['gain15']=sum(x[26]-x[18]>=15 for x in paths)
    return out
def test():
    for i in range(1000):
        p=generate(i,'expanded')
        assert p==generate(i,'expanded')
        for plan in ('natural','velocity','breakout','injury'):
            assert all(120<=v<=170 for v in path(p,plan).values())
        assert path(p,'injury')[27]<=path(p,'natural')[27]
        assert path(p,'velocity')[26]>=path(p,'natural')[26]
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(test=test(),n=50000,result=probe()),indent=2))
