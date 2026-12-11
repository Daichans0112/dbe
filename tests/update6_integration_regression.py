"""Production growth G, budgets, match policy and saved career integration."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from math import isclose
from random import Random
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from career_info import measured_ability
from daily_checkpoint import advance_days
from player_store import Player
from simulation_lab import advance_season
from training import PLANS, apply, daily
from traits import develop
from update6_model import remaining_growth


def actor(role, age, peak=28, room=20):
    b=Bridge()
    b.step(dict(op='new',seed=919,teams=2,games=(58,48),role=role,update6_model=1))
    row=next(p for p in current_players(b.state) if p['id']==b.state['focus'])
    row['ability'].update(age=age,peak=peak,skill=[60.]*3,talent=[60.+room]*3)
    row.update(fatigue=0.,injured_until=0,rest_until=0)
    return b,Player(**deepcopy(row))


def reconcile(before, after, sources):
    for key,value in before.items():
        assert isclose(after[key]-value,sum(row.get(key,0) for row in sources.values()),abs_tol=1e-9)


def mature_matrix():
    count=0
    for role in ('B','P'):
        _,template=actor(role,34)
        for plan,axis in PLANS[role].items():
            for age in (28,29,34,39):
                for days in (0,42,143):
                    for room in (0,4,12):
                        p=deepcopy(template)
                        a=p.ability
                        a.update(age=age,skill=[60.]*3,talent=[60.+room]*3)
                        a.pop('career_observations',None)
                        for day in range(days):
                            p.fatigue=0.
                            daily(p,plan,day,143)
                        gain=a['skill'][axis]-60.
                        assert gain<=room and (gain>0)==bool(days and room)
                        assert all(x==60 for j,x in enumerate(a['skill']) if j!=axis)
                        assert 'training_credit' not in a
                        before=measured_ability(p)
                        control=deepcopy(p)
                        control.ability['growth_g'].pop('maintenance',None)
                        develop(p,Random(33),2027,observe=True)
                        develop(control,Random(33),2027)
                        year=a['career_observations']['2027']
                        reconcile(before,measured_ability(p),year.get('annual_sources',{}))
                        saved=a['skill'][axis]-control.ability['skill'][axis]
                        assert saved>=0
                        assert isclose(saved,year.get('applied_maintenance',{}).get('skill'+str(axis),0),abs_tol=1e-10)
                        assert not {'focus_exposure','mature_exposure','maintenance'} & a['growth_g'].keys()
                        annual=a['skill'][:]
                        choice=apply(p,plan,2027)
                        assert choice['before']==annual and choice['after']==a['skill']
                        count+=1
    return count


def young_matrix():
    count=0
    for role in ('B','P'):
        _,template=actor(role,21)
        for plan,axis in PLANS[role].items():
            for days in (0,42,143):
                p=deepcopy(template)
                a=p.ability
                for day in range(days):
                    p.fatigue=0.
                    assert daily(p,plan,day,143)
                if days:
                    assert a['training_credit'][axis]>0
                    assert a['growth_g']['focus_exposure'][axis]>0
                observed=deepcopy(p)
                p.injured_until=200
                assert daily(p,plan,150,143) is None
                p.injured_until=0
                assert p.ability==observed.ability
                start=a['skill'][:]
                develop(p,Random(33),2027,observe=True)
                budget=a['career_observations']['2027']['growth_budget']
                assert budget['annual_used']<=budget['annual_available']+1e-9
                assert budget['daily']==sum(observed.ability.get('training_credit',[]))
                assert all(a['skill'][j]>=start[j] for j in range(3))
                assert 'training_credit' not in a and 'focus_exposure' not in a['growth_g']
                count+=1
        p=deepcopy(template)
        a=p.ability
        before=[60.,60.,60.]
        a['talent']=before[:]
        a['growth_g']['discovered']=True
        budget=remaining_growth(a,before,before[:],2027,[100.,0.,0.],[1.,0.,0.])
        assert budget['annual_available']==0 and a['skill']==before
        a['talent']=[60.,60.01,60.]
        budget=remaining_growth(a,before,before[:],2028,[0.,0.,0.],[1.,0.,0.])
        assert a['skill'][1]<=60.01 and a['skill'][0]==60. and a['skill'][2]==60.
        crossing=deepcopy(template)
        crossing.ability['age']=27
        plan=next(iter(PLANS[role]))
        daily(crossing,plan,0,143)
        assert 'training_credit' in crossing.ability
        develop(crossing,Random(33),2027)
        assert crossing.ability['age']==28 and 'training_credit' not in crossing.ability
        daily(crossing,plan,365,143)
        assert 'maintenance' in crossing.ability['growth_g'] and 'training_credit' not in crossing.ability
    return count


def saved_career():
    path=dict(op='new',seed=919,teams=2,games=(52,44),role='P',pitch_experiment=1,
              update6_model=1,economy_policy=3)
    b=Bridge()
    b.step(path)
    assert b.state['engine']=='2.22-update6-g1-pitch-exp1-choices1-day0'
    assert b.view()['pitch_profile'] is not None and 'growth_g' not in b.view()['player']['ability']
    assert b.view()['career_info']['model_g']
    b.step(dict(op='season_training',plan='control'))
    assert advance_days(b.state,9,True)==advance_days(advance_days(b.state,3,True),6,True)
    b.step(dict(op='advance',days=7))
    raw=json.dumps(b.state)
    loaded=Bridge()
    loaded.restore({'auto':raw},present=False)
    assert b.state==loaded.state
    for bridge in (b,loaded):
        advance_season(bridge,bridge.step,
                       observe_market=lambda _:bridge.step(dict(op='training',plan='control')))
    assert b.state==loaded.state and b.archive()==loaded.archive()
    assert b.state['economy']['active'] and b.archive()
    assert all('growth_g' in p['ability'] for p in current_players(b.state))
    for mutation in ('policy','growth','match','player'):
        broken=json.loads(raw)
        if mutation=='policy':broken.pop('update6_model')
        if mutation=='growth':broken.update(growth_experiment=2)
        if mutation=='match':broken.update(match_model=0)
        if mutation=='player':broken['partial']['players'][0]['ability'].pop('growth_g')
        try:
            Bridge().restore({'auto':json.dumps(broken)},present=False)
        except ValueError:
            pass
        else:
            raise AssertionError(mutation)
    for match in (0,1):
        try:
            Bridge().step(dict(path,match_model=match))
        except ValueError:
            pass
        else:
            raise AssertionError('Inconsistent match policy accepted')
    ordinary=Bridge()
    ordinary.step(dict(path,pitch_experiment=0,update6_model=0,match_model=2))
    assert not ordinary.view()['career_info']['model_g']
    assert ordinary.state['engine']=='2.22-choices1-day0'
    assert b.state['history'][-1]['leagues'] != advance_days(ordinary.state,52,True)['offseason']['result']['leagues']


if __name__=='__main__':
    with redirect_stdout(StringIO()),patch('traits.EVENTS',{}),patch('awakening.awaken',return_value=None):
        mature=mature_matrix()
        young=young_matrix()
    with redirect_stdout(StringIO()):
        saved_career()
    print(f'Update 6 G: {mature} mature / {young} youth cases, full replay, archive, pitch and legacy passed')
