"""Independent weapon generation experiment; synthetic entrants, not product distributions."""
from random import Random
from collections import Counter
from math import exp
import json

CATALOG={
 'P':('finisher','first_look','groundball','repeat_delivery','endurance','short_rest'),
 'B':('high_ball','two_strike','patience','first_step','range','base_running'),
}
# Illustrative frequency and ceilings, deliberately independent of core talent.
TIERS=(('ordinary',.70,0,0),('notable',.25,.15,.40),('exceptional',.045,.40,.75),('historic',.005,.75,1.20))
def generate(seed,pid,role):
    r=Random(f'DBE-weapon-probe-v1:{seed}:{pid}:{role}')
    u=r.random()
    for tier,w,lo,hi in TIERS:
        if u<w:break
        u-=w
    return dict(tier=tier,kind=None if tier=='ordinary' else r.choice(CATALOG[role]),
                potential=r.uniform(lo,hi),readiness=r.uniform(.2,.8))
def effective(w,support):
    # Smooth usability gate: elite potential need not mean immediate elite output.
    return w['potential']*w['readiness']*(.25+.75*max(0,min(1,support)))
def probe(n=100000):
    counts=Counter();low=Counter();examples=[]
    for i in range(n):
        role='P' if i%2 else 'B'
        r=Random(f'core-proxy:{i}')
        skills=[max(0,min(100,r.gauss(45,12))) for _ in range(3)]
        w=generate(42,i,role)
        counts[w['tier']]+=1
        if sum(skills)/3<45:
            low[w['tier']]+=1
            if w['tier']=='historic' and len(examples)<5:
                examples.append(dict(id=i,role=role,skills=skills,weapon=w,
                    now=effective(w,.25),supported=effective(dict(w,readiness=.9),.8)))
    return dict(n=n,counts=dict(counts),low_core=dict(low),examples=examples)
def test():
    assert abs(sum(x[1] for x in TIERS)-1)<1e-12
    for i in range(1000):
        w=generate(42,i,'P')
        assert w==generate(42,i,'P')
        assert 0<=effective(w,0)<=effective(w,1)<=w['potential']
        assert (w['kind'] is None)==(w['tier']=='ordinary')
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(tests=test(),result=probe()),indent=2))
