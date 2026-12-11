"""Research only: separate physical capacity from technical expression.
Paired synthetic conditional reform cases; not natural event incidence."""
from random import Random
from statistics import mean
import json, math

def generate(i):
    r=Random(f'velocity-reform-v2:{i}')
    z=r.gauss(0,1);u=r.random()
    peak=max(132,min(180,155+4.5*z+(5 if u<.09 else 0)+(4 if u<.012 else 0)-.498))
    ap=r.randint(23,29)
    return peak,ap,r.uniform(.55,1.15),r.uniform(.25,.65),r.uniform(.94,.99),r.random()
def cap(x,limit):
    # Smooth compression above 165; no artificial pile-up at ceiling.
    return x if x<=165 else limit-(limit-165)*math.exp(-(x-165)/(limit-165))
def path(p,limit,reform=False,age_event=36):
    peak,ap,g,d,eff,u=p
    out={}
    for age in range(18,45):
        physical=peak-max(0,ap-age)*g-max(0,age-ap)*d
        base=min(.995,eff+.0015*(age-18))
        # Conditional response to an actual eligible intervention.
        # Nonresponders remain identical; no automatic transfer bonus.
        delta=(.065 if u<.025 else .035 if u<.15 else .012 if u<.4 else 0)
        fraction=max(0,min(1,(age-age_event+1)/2)) if reform else 0
        efficiency=min(.999,base+delta*fraction)
        out[age]=cap(physical*efficiency,limit)
    return out
def probe(n=50000):
    ps=[generate(i) for i in range(n)]
    out={}
    for limit in (170,172):
        base=[path(p,limit) for p in ps]
        reform=[path(p,limit,True) for p in ps]
        row={}
        for name,paths in [('baseline',base),('conditional_reform',reform)]:
            row[name]={str(a):dict(mean=round(mean(x[a] for x in paths),3),ge160=sum(x[a]>=160 for x in paths),ge165=sum(x[a]>=165 for x in paths),ge170=sum(x[a]>=170 for x in paths)) for a in (26,36,37,40)}
            row[name]['late_record']=sum(max(x[a] for a in range(36,45))>max(x[a] for a in range(18,36)) for x in paths)
        gains=[b[37]-a[37] for a,b in zip(base,reform)]
        row['paired_gain']=dict(mean=round(mean(gains),4),ge3=sum(g>=3 for g in gains),ge5=sum(g>=5 for g in gains),zero=sum(abs(g)<1e-9 for g in gains))
        out[str(limit)]=row
    return out
def test():
    for i in range(1000):
        p=generate(i)
        for limit in (170,172):
            a=path(p,limit);b=path(p,limit,True)
            assert all(a[k]==b[k] for k in range(18,36))
            assert all(a[k]<=b[k]<limit for k in a)
            assert all(path(p,170)[k]<=path(p,172)[k] for k in a)
    assert cap(165,170)==165 and cap(165,172)==165
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(test=test(),n=50000,result=probe()),indent=2))
