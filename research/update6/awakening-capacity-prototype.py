"""Research-only hidden awakening capacity prototype. No product imports or save migration."""
from dataclasses import dataclass, replace
from random import Random
from collections import Counter
import json

@dataclass(frozen=True)
class Capacity:
    maximum:int
    count:int=0
    early_due:bool=False
    late_due:bool=False
    last_year:int=-100
    used:tuple=()

def initial(seed, pid, genius=False, late_potential=False):
    # Illustrative distribution, not calibrated or approved.
    u=Random(f'capacity-probe:{seed}:{pid}').random()
    maximum=1 if u<.94 else 2 if u<.995 else 3
    return Capacity(max(maximum, int(genius)+int(late_potential), 1),
                    early_due=genius, late_due=late_potential)

def attempt(state, *, year, eligible, active, late_phase, early_deadline, late_deadline, draw, hazard):
    if not active or state.count>=state.maximum or year-state.last_year<2:
        return state,None
    pool=tuple(x for x in eligible if x not in state.used)
    if not pool:return state,None
    # A reserved late entitlement cannot be consumed by an ordinary early roll.
    reserved=int(state.late_due and not late_phase)
    if state.maximum-state.count<=reserved:return state,None
    force_early=state.early_due and early_deadline
    force_late=state.late_due and late_phase and late_deadline
    if not (force_early or force_late or draw<hazard):return state,None
    kind=pool[min(len(pool)-1,int(draw*len(pool)))]
    # Distinct entitlements require distinct realized events.
    fulfill_late=state.late_due and late_phase and (force_late or not state.early_due)
    fulfill_early=state.early_due and not fulfill_late
    return replace(state,count=state.count+1,last_year=year,used=state.used+(kind,),
                   early_due=state.early_due and not fulfill_early,
                   late_due=state.late_due and not fulfill_late),kind

def test():
    args=dict(year=10,eligible=('skill0','insight'),active=True,late_phase=False,
              early_deadline=False,late_deadline=False,draw=.99,hazard=.1)
    s=Capacity(1,late_due=True)
    assert attempt(s,**dict(args,draw=0))[0]==s
    assert attempt(s,**dict(args,late_phase=True,late_deadline=True))[0].count==1
    assert attempt(s,**dict(args,active=False,late_phase=True,late_deadline=True))[0]==s
    assert attempt(s,**dict(args,eligible=(),late_phase=True,late_deadline=True))[0]==s
    s=Capacity(2,early_due=True,late_due=True)
    t,k=attempt(s,**dict(args,early_deadline=True))
    assert t.count==1 and not t.early_due and t.late_due
    assert attempt(t,**dict(args,year=11,late_phase=True,late_deadline=True))[0]==t
    u,k2=attempt(t,**dict(args,year=12,late_phase=True,late_deadline=True))
    assert u.count==2 and not u.late_due and k!=k2
    assert attempt(u,**dict(args,year=14,draw=0))[0]==u
    assert initial(2,3,True,True)==initial(2,3,True,True)
    assert initial(2,3,True,True).maximum>=2
    # No duplicate subtype; conditional guarantees may remain unfulfilled.
    assert attempt(t,**dict(args,year=12,eligible=(k,),late_phase=True,late_deadline=True))[0]==t
    return 10

def probe(n=10000):
    out={}
    for label,genius,late in [('ordinary',False,False),('genius',True,False),('late',False,True),('both',True,True)]:
        counts=Counter()
        for pid in range(n):
            s=initial(42,pid,genius,late)
            for y in range(20):
                s,_=attempt(s,year=y,eligible=tuple(f'axis{i}' for i in range(6)),active=True,
                            late_phase=y>=12,early_deadline=y>=7,late_deadline=y>=15,
                            draw=Random(f'draw:{pid}:{y}').random(),hazard=.15)
            counts[s.count]+=1
        out[label]=dict(counts)
    return out

if __name__=='__main__':
    print(json.dumps(dict(assertions=test(),synthetic=probe()),indent=2))
