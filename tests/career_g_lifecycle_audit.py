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


def guaranteed_path(path):
    from simulation_lab import advance_season
    state=json.loads(path.read_text())
    active=state['economy']['active']
    player=max((p for p in state['players'] if p['league'] in ('farm','first')
                and active[str(p['id'])]['end']>=state['next_year']+2),
               key=lambda p:p['ability']['age'])
    state['focus']=player['id']
    state.pop('season_training',None)
    state['economy']['earnings']={}
    b=Bridge()
    b.restore({'auto':json.dumps(state)},present=False)
    for _ in range(3):
        advance_season(b,b.step)
    year=b.state['next_year']
    obligations=b.state['economy']['dead']
    data=dict(seed=state['seed'],original_focus=player['id'],year=year,obligations=obligations)
    if obligations:
        # Observe an actual league-generated debt without changing its terms.
        b.state['focus']=obligations[0]['player']
        b.state['economy']['earnings']={}
        expected=sum(c['salary'] for c in obligations if c['player']==b.state['focus']
                     and c['start']<=year<=c['end'])
        advance_season(b,b.step)
        earned=b.state['economy']['earnings'][str(year)]
        assert earned['guarantee']==expected
        data.update(payee=b.state['focus'],earned=earned)
    return data


if __name__=='__main__':
    import argparse
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guarantee',type=Path)
    args=parser.parse_args()
    with redirect_stdout(io.StringIO()):
        rows=guaranteed_path(args.guarantee) if args.guarantee else [audit(seed) for seed in (42,509,510,511)]
    print(json.dumps(rows,indent=2))
