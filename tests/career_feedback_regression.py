"""Check displayed provenance, goal ladders and saved event alternatives."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from math import isclose
from random import Random
from unittest.mock import patch

from awakening import commit
from browser_bridge import Bridge, current_players
from career_info import comparison, development_status, ladder, measured_ability, recorded_ladder
from career_turning_points import ENCOUNTER
from daily_checkpoint import advance_days
from player_store import Player
from season_events import describe, npc_decision, resolve, variants
from simulation_lab import advance_season
from traits import develop


def fixture(age=34, peak=28, cap=82):
    b=Bridge()
    b.step(dict(op='new',seed=823,teams=2,games=(56,48),role='B'))
    b.step(dict(op='advance',days=1))
    state=b.state
    player=next(p for p in current_players(state) if p['id']==state['focus'])
    player['ability'].update(age=age,peak=peak,skill=[65.,62.,60.],talent=[cap,82,82])
    player['ability'].pop('career_observations',None)
    player['fatigue']=0
    player['injured_until']=0
    state['season_training']=dict(id=player['id'],plan='contact')
    state['offer_year']=2027
    state['notifications']=[]
    return b,player


def observed(b):
    return Player(**next(p for p in current_players(b.state) if p['id']==b.state['focus']))


def reconcile(net, sources):
    for key,amount in net.items():
        assert isclose(amount,sum(v.get(key,0.) for v in sources.values()),abs_tol=.001)


def training():
    for age,expected in ((21,'development'),(28,'mature'),(34,'maintenance')):
        b,_=fixture(age)
        assert development_status(observed(b))==expected
        assert b.view()['career_info']['growth']['month'] is None
        b.state=advance_days(b.state,1,True)
        b.step(dict(op='advance',days=30))
        growth=b.view()['career_info']['growth']
        practice=growth['practice']['contact']
        if age<28:
            assert practice['gains']['skill0']>0 and not growth['pending_maintenance']
        else:
            assert not practice['gains'] and growth['pending_maintenance']['skill0']>0
            assert practice['maintenance_days']==practice['sessions']
        assert growth['month']['skill1']==0
        assert 'peak' not in b.view()['player']['ability'] and 'talent' not in b.view()['player']['ability']
    capped,_=fixture(21,cap=65)
    capped.step(dict(op='advance',days=7))
    assert capped.view()['career_info']['growth']['practice']['contact']['no_gain_days']>0

    veteran,_=fixture()
    player=observed(veteran)
    player.ability['training_credit']=[.8,0,0]
    player.ability['secret_awakenings']=[]
    before=measured_ability(player)
    def awaken(p,year,age,peak,**_):
        return {'secret':commit(p.ability,year,'skill_breakthrough',0,Random(21))}
    with patch('awakening.awaken',awaken):
        develop(player,Random(21),2027,observe=True)
    evidence=player.ability['career_observations']['2027']
    assert evidence['applied_maintenance']['skill0']>0
    assert evidence['annual_sources']['awakening']['skill0']>0
    assert evidence['annual_sources']['aging']['speed']<0
    reconcile({k:v-before[k] for k,v in measured_ability(player).items()},evidence['annual_sources'])
    advance_season(veteran,veteran.step)
    annual=veteran.view()['career_info']['growth']['previous_offseason']
    reconcile(annual['net'],annual['sources'])


def goals():
    p=Player(1,'B',dict(skill=[50]*3),0,'first')
    state=vars(p)
    assert ladder(p,2027,1,143)[0]['target']==1
    p.records={'2027:first':{'1B':100,'G':70},'2027:farm':{'1B':400}}
    targets=ladder(p,2027,74,143)
    assert any(x['label']=='一軍通算安打' and x['target']==200 and x['current']==100 for x in targets)
    assert all(x['target']>x['current'] for x in targets)
    assert any(m['label']=='一軍通算安打 100' for m in recorded_ladder(state))
    p.league='farm'
    assert all(x['label'].startswith('二軍') for x in ladder(p,2027,74,120))
    p.league='unsigned'
    assert not ladder(p,2027,74,143)
    p.league='first'
    assert all(x['period']=='通算' for x in ladder(p,2027,143,143))


def events():
    b,player=fixture(21)
    seed=b.state['seed']
    peers=[p for p in current_players(b.state)
           if p['role']==player['role'] and p['club']==player['club'] and p['id']!=player['id']]
    mentor=next(p for p in peers if p['league']=='first')
    offer=dict(key='fixture',event='season_coach_offer',kind=ENCOUNTER,plan='mentor',day=1,
               duration=14,details=dict(partner=mentor['id'],name='先輩',known=False,techniques=[],intensive=True))
    assert len(describe(offer)['options'])==2
    assert len(describe(variants(dict(offer,duration=5)))['options'])==2
    assert len(describe(variants(dict(offer,duration=7)))['options'])==2
    offer=variants(offer)
    assert len(describe(offer)['options'])==3
    b.state['season_offer']=offer
    raw=json.dumps(b.state)
    for choice,days in (('accept',14),('short_mentor',7),('decline',0)):
        branch=Bridge()
        branch.restore({'auto':raw},present=False)
        branch.step(dict(op='choose',key='fixture',decision=choice))
        chosen=observed(branch)
        project=chosen.ability.get('event_training')
        assert (project['until']-project['start'] if project else 0)==days
        assert branch.state['events'][-1]['decision']==choice
        assert not (choice=='short_mentor' and 'sessions' in project)
        resume=Bridge()
        resume.restore({'auto':json.dumps(branch.state)},present=False)
        assert resume.state==branch.state
        restored=advance_days(resume.state,7,True)
        split=advance_days(advance_days(branch.state,3,True),4,True)
        assert restored==split
        if choice=='short_mentor':
            assert not observed_from(restored).ability.get('event_training')
            assert any(e['event']=='first_team_mentor_end' for e in restored['events'])
            assert restored['season_training']['plan']=='contact'
        if choice=='decline':
            assert not any(e['event']=='first_team_mentor_end' for e in restored['events'])
    fatigued=Player(**deepcopy(player))
    fatigued.fatigue=99
    assert npc_decision(seed,2027,fatigued,offer)=='decline'
    fatigued.fatigue=0
    fatigued.ability['age']=fatigued.ability['peak']
    assert npc_decision(seed,2027,fatigued,offer)=='short_mentor'
    rest=variants(dict(kind='record_chase_rest',plan='rest',day=1,duration=3))
    for choice,until in (('decline',0),('short_rest',2),('accept',4)):
        p=Player(**deepcopy(player))
        result=resolve(p,rest,2027,choice)
        assert p.rest_until==until and result['decision']==choice


def observed_from(state):
    b=Bridge()
    b.state=state
    return observed(b)


if __name__=='__main__':
    with redirect_stdout(StringIO()):
        training()
        goals()
        events()
    print('Career feedback: phase/credit/aging/awakening, goals and three-choice replay passed')
