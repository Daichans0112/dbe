"""Research-only repertoire proxy. No pitch-by-pitch simulation or product changes.
All coefficients and fictional fixtures are hypotheses, not fitted baseball data."""
from dataclasses import dataclass
from math import exp
import json

@dataclass(frozen=True)
class Pitch:
    name:str
    velocity:float
    x:float
    y:float
    deception:float
    suppression:float
    command:float
    mastery:float
    share:float

def clamp(x,lo=0,hi=1):return max(lo,min(hi,x))
def sigmoid(p,d):return p*exp(d)/(1-p+p*exp(d))
def metrics(pitches,craft):
    assert pitches and abs(sum(p.share for p in pitches)-1)<1e-9
    assert all(0<=p.share<=1 and 0<=p.mastery<=1 for p in pitches)
    # Each pitch's effect weighted by actual usage. Velocity, movement and deception
    # contribute once; movement magnitude is not intrinsically always better.
    k=h=z=0
    for p in pitches:
        m=p.mastery
        k+=p.share*m*(.42*(p.velocity-145)/15+.75*(p.deception-50)/25)
        h+=p.share*m*(p.suppression-50)/25
        z+=p.share*(m*(p.command-50)/25-(1-m)*.4)
    # Pairwise diversity bounded by usage and sequencing competence.
    # Only a proxy for contrast; not a claim of tunneling or actual sequencing.
    contrast=0
    for i,p in enumerate(pitches):
        for q in pitches[i+1:]:
            distance=clamp(abs(p.velocity-q.velocity)/25 + ((p.x-q.x)**2+(p.y-q.y)**2)**.5/40)
            contrast+=2*p.share*q.share*p.mastery*q.mastery*distance
    k+=.65*contrast*clamp(craft/100)
    h+=.25*contrast*clamp(craft/100)
    return k,h,z,contrast

def probabilities(k,h,z):
    bb=sigmoid(.078,-.22*z)
    strike=(1-bb)*sigmoid(.21,.28*k)
    hr=(1-bb-strike)*sigmoid(.027,-.25*h)
    hit=(1-bb-strike-hr)*sigmoid(.295,-.12*h)
    return dict(BB=bb,K=strike,HR=hr,BIP_H=hit,OUT=1-bb-strike-hr-hit)

def fixture():
    fast=Pitch('fastball',157,0,15,72,67,55,.9,.55)
    fork=Pitch('fork',145,3,-15,85,75,45,.85,.45)
    slow=Pitch('fastball',139,0,12,51,53,85,.95,.45)
    curve=Pitch('curve',112,-15,-20,82,80,78,.95,.30)
    change=Pitch('changeup',125,14,-8,85,76,82,.95,.25)
    elite=Pitch('fastball',166,0,20,95,92,85,.98,.55)
    elitefork=Pitch('fork',150,4,-18,95,92,85,.98,.45)
    return {'power_low_craft':([fast,fork],35),'power_high_craft':([fast,fork],85),
       'finesse':([slow,curve,change],90),'elite':([elite,elitefork],90)}

def probe():
    return {name:dict(metrics=metrics(ps,c),probabilities=probabilities(*metrics(ps,c)[:3])) for name,(ps,c) in fixture().items()}
def test():
    from dataclasses import replace
    for ps,c in fixture().values():
        v=metrics(ps,c);a=probabilities(*v[:3])
        assert abs(sum(a.values())-1)<1e-12 and min(a.values())>=0
        assert metrics(ps,c)==metrics(list(reversed(ps)),c) or all(abs(x-y)<1e-12 for x,y in zip(metrics(ps,c),metrics(list(reversed(ps)),c)))
        unused=Pitch('unused',172,20,20,100,100,100,1,0)
        assert all(abs(x-y)<1e-12 for x,y in zip(v,metrics(ps+[unused],c)))
        assert metrics(ps,90)[0]>=metrics(ps,30)[0]
    # A duplicate split into two identical pitches cannot invent contrast or free value.
    p=Pitch('a',150,0,0,60,60,60,.8,1)
    assert all(abs(x-y)<1e-12 for x,y in zip(metrics([p],80),metrics([replace(p,share=.5),replace(p,share=.5)],80)))
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(test=test(),result=probe()),indent=2))
