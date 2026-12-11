# DBE Update 6 research candidate G
Research only; integrate on dev/v237 after natural-world comparison.
Ability transform per axis (contact,power,eye,K,suppression,control), weights (.4,.2,.35,.45,.3,.35):
```python
import math
def transform(x,w):
    old=2*math.tanh((x-50)/30)
    d=2*math.asinh((x-50)/30)
    slope=2/30/math.cosh(50/30)**2
    tail=old if x<=100 else 2*math.tanh(50/30)+slope*30*math.log1p((x-100)/30)
    return tail+(d-tail)*w
def adj(q,x):
    return 1/(1+math.exp(-math.log(q/(1-q))-x))
def events(b,p,base):
    c,v,e=[transform(x,w) for x,w in zip(b,(.4,.2,.35))]
    k,h,z=[transform(x,w) for x,w in zip(p,(.45,.3,.35))]
    bb=adj(base[0],.45*e-.55*z)
    kk=(1-bb)*adj(base[1],-.23*c+.28*k)
    hr=(1-bb-kk)*adj(base[2],.75*v-.25*h)
    hit=(1-bb-kk-hr)*adj(base[3],.18*c-.12*h)
    d=hit*adj(.19,.18*v)
    t=(hit-d)*.025
    return bb,kk,hr,hit-d-t,d,t
def exceptional_bonus(rng):
    return 18*math.sqrt(-math.log1p(-rng.random()))/math.gamma(1.5)
```
Exceptional potential trait only: choose one axis uniformly; 20% broad bonus to all three, otherwise selected axis only. No hard exceptional cap. Ordinary training ceiling remains 100.
Calibrate base sequentially against existing league BB,K,HR,non-HR hits using identical opponent cohort; preserve fatigue, park, defense and other product modifiers. Research kernel omits those modifiers. Do not blindly replace product match engine. Validate natural frequency of 100+, .400, 60 HR, pitcher distributions. This is a compact transcription of the candidate kernel, not the full original experiment bundle.
