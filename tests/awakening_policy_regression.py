from copy import deepcopy
from unittest.mock import patch
from types import SimpleNamespace
from checkpoint import new
from daily_checkpoint import advance_days
from awakening_policy import version,chance
from awakening import awaken

assert version({})==1
assert version(new())==2
assert version(new(rng_version=2))==1
assert abs(chance(143,143,17)-.20)<1e-12
assert abs(chance(0,143,5)-.11)<1e-12
for v in (0,3,True,'2'):
    try: version({'awakening_policy':v})
    except ValueError: pass
    else: raise AssertionError(v)

class Draw:
    def __init__(self,*args): pass
    def random(self): return .99
p=SimpleNamespace(id=1,ability={'awakening_policy':2})
with patch('awakening.random.Random',Draw),patch('awakening.candidates',return_value=[]):
    assert awaken(p,2027,20,30) is None
    assert 'awakening_misses' not in p.ability
with patch('awakening.random.Random',Draw),patch('awakening.candidates',return_value=[('skill_breakthrough',0)]):
    assert awaken(p,2027,20,30) is None
    assert p.ability['awakening_misses']==1
    old=SimpleNamespace(id=1,ability={})
    assert awaken(old,2027,20,30) is None
    assert old.ability=={}

s=advance_days(new(42,2,(36,30)),1,True)
focus=next(p['id'] for p in s['partial']['players'] if p['role']=='B')
s['focus']=focus
s['season_training']={'id':focus,'plan':'analysis'}
whole=advance_days(deepcopy(s),7,True)
split=deepcopy(s)
for _ in range(7): split=advance_days(split,1,True)
assert whole==split
a=next(p['ability'] for p in whole['partial']['players'] if p['id']==focus)
assert a['awakening_policy']==2
assert 0<a['awakening_practice_days']<=7
print('Production awakening policy and split replay passed')
