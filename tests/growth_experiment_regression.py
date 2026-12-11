"""Experiment factors, shared roster application and exact checkpoint replay."""
from copy import deepcopy
import json

from browser_bridge import Bridge, current_players
from daily_checkpoint import advance_days
from growth_experiment import setup, discover
from simulation_lab import advance_season


def build(model):
    b=Bridge()
    b.step(dict(op='new',seed=509,teams=2,games=(46,40),growth_experiment=model))
    return b


base=build(0)
candidate=build(7)
for before,after in zip(current_players(base.state),current_players(candidate.state)):
    assert before['ability']['skill']==after['ability']['skill']
    assert before['records']==after['records']
    assert after['ability']['growth_experiment']==7
assert base.state['engine']=='2.22' and 'growth_experiment' not in base.state
assert candidate.state['engine']=='2.22-growth-exp1'
a=deepcopy(current_players(base.state)[0]['ability'])
b=deepcopy(a)
setup(a,2)
setup(b,7)
assert a['growth_rates']==b['growth_rates']
assert 'growth_rates' not in candidate.view()['player']['ability']
raw=json.dumps(candidate.state)
restored=Bridge()
restored.restore({'auto':raw},present=False)
assert advance_days(candidate.state,7,True)==advance_days(advance_days(restored.state,3,True),4,True)
advance_season(restored,restored.step)
assert all(p['ability']['growth_experiment']==7 for p in current_players(restored.state))
assert any(p['ability'].get('growth_last') for p in current_players(restored.state))
broken=json.loads(raw)
del broken['growth_experiment']
try:
    Bridge().restore({'auto':json.dumps(broken)},present=False)
except ValueError:
    pass
else:
    raise AssertionError('an unversioned roster cannot run experimental growth')
b.update(awakening_practice_days=0,awakening_practice_year=2027)
before=b['growth_reserve'][:]
assert discover(b,2027,[1,0,0],18,30) is None
assert before==b['growth_reserve']
print('Factor separation, identical first-day skills/results, full season, hidden fields and exact split replay passed')
