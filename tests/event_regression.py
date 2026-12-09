"""Contextual offer, provenance and shared NPC intervention regression."""
import contextlib
import io
from collections import Counter
from copy import deepcopy
import json

from browser_bridge import Bridge, current_players
from integrated import run
from player_store import Player
from season_events import PROJECTS, offer, resolve, trigger_day


def test_projects():
    data=dict(id=7,role='B',league='first',club=0,fatigue=13,
              records={'2027:first':{'1B':1900}},
              ability=dict(age=21,skill=[55]*3,talent=[62]*3,apt={'C':62},catching=62))
    chance=offer(data,40,2027,expanded=True)
    assert chance['kind']=='record_chase_rest'
    a=Player(**deepcopy(data))
    b=Player(**deepcopy(data))
    result=resolve(a,chance,2027,True)
    assert result==resolve(b,chance,2027,True) and a==b
    assert a.rest_until==43 and result['effect']=={'plan':'rest','days':3}
    declined=Player(**deepcopy(data))
    assert resolve(declined,chance,2027,False)['effect'] is None
    assert declined.rest_until==0
    later=dict(vars(a),fatigue=0)
    follow=offer(later,40,2028,expanded=True)
    assert follow['kind']=='return_to_field' and follow['plan']=='fielding'
    accepted=resolve(a,follow,2028,True)
    assert accepted['effect']=={'plan':'fielding','days':7}
    assert a.ability['event_training']['until']==412
    with_same_history=dict(vars(a),fatigue=14)
    # A duplicate resolution must abort before mutating rest/project state.
    snapshot=deepcopy(a)
    try:
        resolve(a,follow,2028,True)
    except ValueError:
        assert a==snapshot
    else:
        raise AssertionError('duplicate resolution accepted')
    assert offer(with_same_history,41,2028,expanded=True)['key']=='season:2028'


def test_mentor_chain_and_cooldown():
    p=dict(id=8,role='P',league='first',club=0,
           ability=dict(age=26,skill=[60]*3,talent=[65]*3,mentor_history=[dict(day=25,gain=.4)]))
    source=offer(p,40,2027,expanded=True)
    assert source['kind']=='mentor_practice'
    player=Player(**p)
    resolve(player,source,2027,True)
    before=offer(vars(player),40,2028,expanded=True)
    assert before['kind'] not in ('mentor_practice','adapt_after_mentor')
    player.ability['mentor_history'].append(dict(day=390,gain=.2))
    after=offer(vars(player),40,2028,expanded=True)
    assert after['kind']=='adapt_after_mentor'
    assert after['plan']=='adaptation'


def test_catalog_eligibility():
    base=dict(id=1,role='B',league='first',club=0,
              ability=dict(age=27,skill=[60]*3,talent=[65]*3))
    fixtures={
      'return_to_throwing':dict(role='P', ability=dict(season_event_log=[
          dict(kind='recovery',year=2027,accepted=True,absolute_day=40)])),
      'return_to_field':dict(ability=dict(season_event_log=[
          dict(kind='recovery',year=2027,accepted=True,absolute_day=40)])),
      'record_chase_rest':dict(fatigue=14,records={'2027:first':{'1B':1900}}),
      'short_turnaround':dict(role='P',fatigue=20,last_played=404),
      'farm_catcher':dict(league='farm',ability=dict(apt={'C':65},catching=60)),
      'restore_contact':dict(form=-1),
      'runner_control':dict(role='P',ability=dict(quick=40)),
      'pitch_repertoire_review':dict(role='P',ability=dict(technologies=[{'id':'test'}])),
      'mentor_practice':dict(ability=dict(mentor_history=[dict(day=25,gain=.2)])),
      'running_adjustment':dict(ability=dict(age=22,speed=45)),
      'veteran_throwing':dict(ability=dict(age=33,arm=45)),
      'adapt_after_mentor':dict(ability=dict(mentor_history=[dict(day=392,gain=.2)],
          season_event_log=[dict(kind='mentor_practice',year=2027,accepted=True,absolute_day=25)])),
    }
    assert fixtures.keys()==PROJECTS.keys()
    for expected,changes in fixtures.items():
        player=deepcopy(base)
        player['ability'].update(changes.get('ability',{}))
        player.update({key:value for key,value in changes.items() if key!='ability'})
        event=offer(player,40,2028,expanded=True)
        assert event['kind']==expected,(expected,event['kind'])
        effect=resolve(Player(**player),event,2028,True)['effect']
        assert effect=={'plan':event['plan'],'days':event['duration']}
        assert offer(player,40,2029,expanded=True)['kind']!=expected or PROJECTS[expected][3]==1


def test_project_drives_actual_training():
    with contextlib.redirect_stdout(io.StringIO()):
        start=run(seed=42,teams=2,games=(72,64),stop_day=1,focus=1)
    baseline=deepcopy(start)
    player=next(p for p in start['players'] if p['id']==1)
    assert player['role']=='B'
    player['ability']['speed']=50
    next(p for p in baseline['players'] if p['id']==1)['ability']['speed']=50
    player['ability']['event_training']=dict(plan='sprint',until=3)
    with contextlib.redirect_stdout(io.StringIO()):
        trained=run(seed=42,teams=2,games=(72,64),stop_day=2,resume=start,focus=1)
        unchanged=run(seed=42,teams=2,games=(72,64),stop_day=2,resume=baseline,focus=1)
    assert next(p for p in trained['players'] if p['id']==1)['ability']['speed']>50
    assert next(p for p in unchanged['players'] if p['id']==1)['ability']['speed']==50


def test_bridge_and_npc_split():
    b=Bridge()
    b.act(dict(op='new',seed=42,role='B'))
    pid=b.state['focus']
    day=trigger_day(42,2027,pid)
    b.act(dict(op='advance',days=200))
    assert b.view()['day']==day and len(b.view()['choices'])==1
    c=Bridge()
    c.restore(b.slots)
    selected=c.view()['choices'][0]
    c.act(dict(op='choose',key=selected['key'],decision='accept'))
    assert not c.view()['choices']
    assert c.view()['events'][-1]['accepted']
    focus=next(p for p in current_players(c.state) if p['id']==pid)
    assert len(focus['ability']['season_event_log'])==1
    legacy=deepcopy(b.state)
    legacy['season_offer']=dict(key=f'season:{2027}',event='season_coach_offer',
                                kind='coach_focus',plan='contact',day=day)
    c.restore({'auto':json.dumps(legacy)})
    c.act(dict(op='choose',key=f'season:{2027}',decision='accept'))
    assert c.view()['season_training']=='contact'
    for seed in (42,91):
        with contextlib.redirect_stdout(io.StringIO()):
            single=run(seed=seed,teams=2,games=(72,64),stop_day=68,focus=1)
            split=run(seed=seed,teams=2,games=(72,64),stop_day=41,focus=1)
            split=run(seed=seed,teams=2,games=(72,64),stop_day=68,
                      resume=json.loads(json.dumps(split)),focus=1)
        assert json.loads(json.dumps(single))==json.loads(json.dumps(split))
        choices=[e for p in single['players'] for e in p['ability'].get('season_event_log',[])]
        applied=[p for p in single['players'] if 'event_training' in p['ability']]
        assert choices and applied and all(len(p['ability'].get('season_event_log',[]))<=1 for p in single['players'])
        print(f'NPC seed {seed}: {len(choices)} choices, {sum(e["accepted"] for e in choices)} accepted, {len(applied)} training projects',
              sorted(Counter(e['kind'] for e in choices).items()))


if __name__=='__main__':
    test_projects()
    test_mentor_chain_and_cooldown()
    test_catalog_eligibility()
    test_project_drives_actual_training()
    test_bridge_and_npc_split()
    print(f'PASS {len(PROJECTS)} new archetypes, shared decision/availability, legacy offer, and split replay')
