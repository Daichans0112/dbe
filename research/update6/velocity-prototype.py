"""Synthetic velocity model, not fitted to NPB microdata. No product writes."""
from random import Random
from statistics import mean
import json

def generate(seed,pid):
    r=Random(f'velocity-v0:{seed}:{pid}')
    peak=max(132,min(169,r.gauss(151.5,4.5)))
    age_peak=r.randint(23,29)
    growth=r.uniform(.55,1.15)
    decline=r.uniform(.25,.65)
    sustain=r.uniform(.2,.9)
    return peak,age_peak,growth,decline,sustain

def velocity(p,age,role='SP',bf=0):
    peak,ap,g,d,s=p
    capacity=peak-max(0,ap-age)*g-max(0,age-ap)*d
    average=capacity-(3.0 if role=='RP' else 4.5)-max(0,bf-8)*(1-s)*.12
    return capacity,average
def quantile(xs,q):return sorted(xs)[int((len(xs)-1)*q)]
def probe(n=50000):
    ps=[generate(42,i) for i in range(n)]
    out={}
    for age in (18,22,26,30,35,40):
        a=[velocity(p,age) for p in ps]
        out[age]=dict(capacity_mean=mean(x[0] for x in a),sp_mean=mean(x[1] for x in a),
                      rp_mean=mean(velocity(p,age,'RP')[1] for p in ps),
                      capacity_p05=quantile([x[0] for x in a],.05),
                      capacity_p95=quantile([x[0] for x in a],.95),
                      capacity_160=sum(x[0]>=160 for x in a),capacity_165=sum(x[0]>=165 for x in a))
    cases={str(i):{age:[round(x,2) for x in velocity(ps[i],age)] for age in (18,22,26,30,35,40)} for i in (0,1,2)}
    return dict(n=n,ages=out,cases=cases)
def test():
    for i in range(1000):
        p=generate(42,i)
        assert p==generate(42,i)
        for age in (18,26,40):
            cap,sp=velocity(p,age)
            assert sp<velocity(p,age,'RP')[1]<cap
            assert velocity(p,age,'SP',30)[1]<sp
        assert velocity(p,p[1])[0]>=velocity(p,p[1]+1)[0]
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(test=test(),result=probe()),indent=2))
