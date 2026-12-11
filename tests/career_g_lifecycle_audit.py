"""Observe natural contracts and unsigned outcomes with repeatable player choices."""
from contextlib import redirect_stdout
import io
import json

from browser_bridge import Bridge
from career_reentry_regression import player, until_market, finish, restore


def audit(seed, years=12):
    b=Bridge()
    b.step(dict(op='new',seed=seed,teams=2,games=(72,60),economy_policy=3))
    career=[]
    for _ in range(years):
        until_market(b)
        view=b.view()['contracts']
        decision=None
        if view['pending']:
            decision='continue' if view['can_continue'] and not view['options'] else 'auto'
            b.step(dict(op='market_decision',decision=decision))
        resumed=restore(b)
        finish(b)
        finish(resumed)
        assert b.state==resumed.state
        p=player(b)
        year=str(b.state['next_year']-1)
        contract=b.state['economy']['active'].get(str(p['id']))
        career.append(dict(year=int(year),level=p['league'],decision=decision,contract=contract,
                           earnings=b.state['economy'].get('earnings',{}).get(year)))
        if p['league']=='retired':break
    return dict(seed=seed,seasons=career)


if __name__=='__main__':
    with redirect_stdout(io.StringIO()):
        rows=[audit(seed) for seed in (42,509,510,511)]
    print(json.dumps(rows,indent=2))
