"""Isolated weapon development sensitivity study, not a career simulator."""
import json
from math import exp

def effective(p,r,s):return p*r*(.25+.75*s)
def step(r,s,plan,age,learning=1.):
    # Fixed annual resource budget; hypothetical rates.
    w,c={'weapon':(.22,.025),'support':(.035,.15),'balanced':(.12,.085)}[plan]
    decay=max(0,age-32)*.006
    return max(0,min(1,r+(1-r)*w*learning-decay)),max(0,min(1,s+(1-s)*c-decay))
def run(p,r,s,plans,age=19):
    rows=[dict(year=0,r=r,s=s,e=effective(p,r,s))]
    for i,plan in enumerate(plans):
        r,s=step(r,s,plan,age+i)
        rows.append(dict(year=i+1,r=r,s=s,e=effective(p,r,s)))
    return rows
def adaptive(p,r,s,n,age=19):
    plans=[]
    for i in range(n):
        plan=max(('weapon','support','balanced'),key=lambda x:effective(p,*step(r,s,x,age+i)))
        plans.append(plan);r,s=step(r,s,plan,age+i)
    return plans
def test():
    for r in (0,.2,.8,1):
        for s in (0,.2,.8,1):
            for plan in ('weapon','support','balanced'):
                a,b=step(r,s,plan,20)
                assert r<=a<=1 and s<=b<=1
                assert effective(1,a,b)<=1
    assert step(1,1,'balanced',40)[0]<1
    assert run(1,.4,.35,['weapon']*8)==run(1,.4,.35,['weapon']*8)
    return 'PASS'
def probe():
    out={}
    for name,p,r,s in [('raw_weapon',1.1,.25,.7),('missing_support',1.1,.7,.25),('both_raw',1.1,.4,.35),('polished',.35,.8,.8)]:
        plans={k:[k]*8 for k in ('weapon','support','balanced')}
        plans['adaptive']=adaptive(p,r,s,8)
        out[name]={k:dict(plans=v,years=[round(x['e'],4) for x in run(p,r,s,v)]) for k,v in plans.items()}
    return out
if __name__=='__main__':print(json.dumps(dict(tests=test(),cases=probe()),indent=2))
