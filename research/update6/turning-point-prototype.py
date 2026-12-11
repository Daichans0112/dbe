"""Research-only contextual turning point scheduler. No product mutations."""
from dataclasses import dataclass
from random import Random
from collections import Counter
import json

@dataclass(frozen=True)
class Context:
    year:int
    stage:str
    age:int
    active:bool=True
    healthy:bool=True
    farm_years:int=0
    first_debut:bool=False
    transferred:bool=False
    eligible_teacher:bool=False
    legal_trial:bool=False
    overseas:bool=False

# Annual illustrative probabilities, not production tuning.
EVENTS={
 'chance_encounter':(.08,'positive'),
 'manager_trial':(.05,'positive'),
 'debut_insight':(.15,'positive'),
 'rebuild':(.07,'positive'),
 'new_club_fit':(.08,'positive'),
 'new_club_mismatch':(.025,'negative'),
 'star_innovation':(.015,'positive'),
 'star_countermeasure':(.008,'negative'),
 'late_resurgence':(.025,'positive'),
 'legacy_teacher':(.04,'positive'),
 'overseas_adjustment':(.04,'positive'),
 'overseas_slump':(.015,'negative'),
}
def eligible(c):
    if not c.active:return []
    out=[]
    if c.stage=='farm' and c.healthy:
        if c.eligible_teacher:out.append('chance_encounter')
        if c.legal_trial and c.farm_years>=1:out.append('manager_trial')
    if c.first_debut:out.append('debut_insight')
    if c.stage=='slump' and c.healthy:out.append('rebuild')
    if c.transferred:
        out.extend(['new_club_fit','new_club_mismatch'])
        if c.overseas:out.extend(['overseas_adjustment','overseas_slump'])
    if c.stage=='star':out.extend(['star_innovation','star_countermeasure'])
    if c.stage=='veteran' and c.healthy:out.extend(['late_resurgence','legacy_teacher'])
    return out

def offer(seed,pid,c,history):
    if any(y==c.year for y,k in history):return None
    if any(c.year-y<2 for y,k in history):return None
    used={k for y,k in history}
    hits=[k for k in eligible(c) if k not in used and
          Random(f'turning-point-v0:{seed}:{pid}:{c.year}:{k}').random()<EVENTS[k][0]]
    if not hits:return None
    return Random(f'turning-point-choice-v0:{seed}:{pid}:{c.year}').choice(sorted(hits))

def trial_tick(remaining, *, appeared, eligible_today, expired):
    # Count actual appearances, never calendar days. Scheduling is not implemented.
    if expired:return 0
    return max(0,remaining-int(appeared and eligible_today))

def test():
    from dataclasses import replace
    c=Context(2027,'farm',20,farm_years=2,eligible_teacher=True,legal_trial=True)
    assert set(eligible(c))=={'chance_encounter','manager_trial'}
    assert not eligible(replace(c,active=False))
    assert not eligible(replace(c,healthy=False))
    assert 'manager_trial' not in eligible(replace(c,legal_trial=False))
    assert 'chance_encounter' not in eligible(replace(c,eligible_teacher=False))
    assert offer(42,1,c,[(2026,'rebuild')]) is None
    assert offer(42,1,c,[(2027,'rebuild')]) is None
    assert offer(42,1,c,[])==offer(42,1,c,[])
    assert trial_tick(10,appeared=False,eligible_today=True,expired=False)==10
    assert trial_tick(10,appeared=True,eligible_today=True,expired=False)==9
    assert trial_tick(10,appeared=True,eligible_today=False,expired=False)==10
    assert trial_tick(10,appeared=False,eligible_today=True,expired=True)==0
    return 12

def probe(n=10000):
    from dataclasses import replace
    out={}
    for stage in ('farm','slump','star','veteran'):
        counts=Counter();careers=0
        for pid in range(n):
            history=[]
            for year in range(2027,2032):
                c=Context(year,stage,24 if stage!='veteran' else 36,farm_years=2,eligible_teacher=True,legal_trial=True)
                k=offer(42,pid,c,history)
                if k:history.append((year,k));counts[k]+=1
            careers+=bool(history)
        out[stage]=dict(careers_with_event=careers,events=dict(counts),n=n)
    return out
if __name__=='__main__':print(json.dumps(dict(assertions=test(),synthetic=probe()),indent=2))
