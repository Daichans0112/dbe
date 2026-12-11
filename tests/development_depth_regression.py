"""Longitudinal practice decisions, bounded gains, reload, and market preparation."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from json import dumps
from unittest.mock import patch

from browser_bridge import Bridge
from career_reentry_regression import finish, player, restore, until_market
from development_depth import ANNUAL_LIMIT, LEVELS, observe_week, practice
from player_store import Player


def new(role='B', *, depth=1, experience=0):
    b = Bridge()
    b.step(dict(op='new', seed=854, role=role, teams=2, games=(36,30),
                update6_model=1, development_depth=depth, experience_focus=experience))
    return b


def run_intensity():
    for role, axis, plan in (('B',0,'contact'),('P',2,'control')):
        baseline = new(role, depth=0)
        b = new(role)
        assert player(b)['ability']['skill'] == player(baseline)['ability']['skill']
        p = Player(**deepcopy(player(b)))
        p.ability['skill'][axis], p.ability['talent'][axis] = 45., 95.
        p.ability['peak'] = p.ability['age'] + 4
        trials = []
        for level in LEVELS:
            candidate = deepcopy(p)
            for day in range(143):
                candidate.fatigue = 0.  # Controlled low-fatigue reference.
                practice(candidate,axis,level,day,143)
            trials.append(candidate.ability['skill'][axis]-45)
        assert all(x<y for x,y in zip(trials,trials[1:])), trials
        assert trials[-1]<=ANNUAL_LIMIT+1e-9
        with patch('development_depth.Random') as rng:
            rng.return_value.random.return_value=0.
            rng.return_value.randint.return_value=3
            p.fatigue = 11 if role=='B' else 17
            assert practice(p,axis,'limit',1,143)
            assert p.injured_until>=4 and not practice(p,axis,'limit',2,143)
        b.step(dict(op='season_training',plan=plan))
        b.step(dict(op='practice_intensity',level='high'))
        split = restore(b)
        b.step(dict(op='advance',days=7))
        for _ in range(7):
            split.step(dict(op='advance',days=1))
        assert b.state==split.state
        assert restore(b).state==b.state
        assert b.view()['practice_intensity']=='high'
        assert player(b)['ability']['development_practice']['used']>0


def run_unsigned():
    b=new()
    pid=b.state['focus']
    with patch('career.exit_probabilities',side_effect=lambda p,*_,**__: (0,int(p.id==pid))):
        until_market(b)
    b.step(dict(op='market_decision',decision='continue'))
    finish(b)
    assert player(b)['league']=='unsigned'
    p=player(b)
    assert b.view()['unsigned_spell']['unsigned_since']==2028
    assert 'sprint' in b.view()['independent_plans']
    p['ability']['peak']=p['ability']['age']-4
    p['ability']['talent'][0]=max(95,p['ability']['skill'][0]+15)
    b.step(dict(op='independent_plan',plan='contact'))
    b.step(dict(op='practice_intensity',level='high'))
    opening=p['ability']['skill'][0]
    b.step(dict(op='advance',days=7))
    q=player(b)
    assert q['ability']['skill'][0]>opening and q['ability']['independent_progress']['contact']==1
    assert p['records']==q['records']
    solo=Player(**deepcopy(q))
    solo.fatigue=0
    with patch('development_depth.Random') as rng:
        rng.return_value.random.return_value=0.
        rng.return_value.randint.return_value=3
        assert practice(solo,0,'limit',372,36,independent=True)
        assert solo.fatigue>0 and solo.injured_until>372
    target=next(q for q in b.state['partial']['players']
                if q['league']=='farm' and q['role']=='B' and q['club']!=p['club'])
    from offseason import stage
    def capture(s,players,awards):
        focus=next(q for q in players if q.id==pid)
        settlement=s['offseason']['independent_settlement'][0]
        assert settlement['after']==focus.ability['skill']
        assert settlement['before']!=settlement['after']
        return stage(s,players,awards)
    with patch('career.exit_probabilities',side_effect=lambda p,*_,**__: (0,int(p.id==target['id']))):
        with patch('offseason.stage',side_effect=capture):
            until_market(b)
    before=deepcopy(b.state)
    offers=b.view()['contracts']['options']
    assert b.state==before
    resumed=restore(b)
    assert resumed.view()['contracts']['options']==offers
    for controller in (b,resumed):
        controller.step(dict(op='market_decision',decision=offers[0]['slot'] if offers else 'continue'))
        finish(controller)
    assert resumed.state==b.state
    row=[e for e in b.state['events'] if e.get('id')==pid and e['event']=='independent_season']
    assert len(row)==1 and row[0]['sessions']['contact']>1
    assert row[0]['after']==player(b)['ability']['skill']
    assert player(b)['league']==('farm' if offers else 'unsigned')
    bad=deepcopy(b.state)
    bad['practice_intensity']='unrecognized'
    try:
        Bridge().restore({'auto':dumps(bad)},present=False)
    except ValueError:
        pass
    else:
        raise AssertionError('corrupt practice intensity accepted')


def run_experience():
    for role,plan,axis in (('B','contact',0),('P','control',2)):
        b=new(role,experience=1)
        q=Player(**deepcopy(player(b)))
        q.ability['talent'][axis]=max(90.,q.ability['skill'][axis]+15)
        q.ability['peak']=q.ability['age']+2
        comparative=deepcopy(q)
        observe_week(q,dict(K=5,OUT=9,BB=1),7)
        assert q.ability['experience_week']['calls']==15
        assert 0<q.ability['experience_week']['weight']<=.20
        practice(q,axis,'normal',8,143)
        practice(comparative,axis,'normal',8,143)
        assert q.ability['skill']==comparative.ability['skill']
        assert q.ability['growth_g']['focus_exposure'][axis]>comparative.ability['growth_g']['focus_exposure'][axis]
        observe_week(q,{},14)
        assert 'experience_week' not in q.ability
        b.step(dict(op='season_training',plan=plan))
        split=restore(b)
        for _ in range(3):
            b.step(dict(op='advance',days=7))
        for _ in range(21):
            split.step(dict(op='advance',days=1))
        assert b.state==split.state and b.view()['experience_focus']==1


if __name__=='__main__':
    with redirect_stdout(StringIO()):
        run_intensity()
        run_unsigned()
        run_experience()
    print('Depth: four workloads, both roles, injury, calendar split, re-entry evaluation and exact resume passed')
