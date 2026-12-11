"""Provenance, healthy weekly practice and exact save/resume for archive study."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from random import Random
from unittest.mock import patch

from browser_bridge import Bridge
from daily_checkpoint import advance_days
from checkpoint import new
from lineage import technology_lineage
from integrated import run
from player_store import Player
from revival import npc_study, revival_sources, revive_step
from technology import transmit

TECH = dict(id='old', name='記録に残る技術', inventor=10000, inventor_name='創始者',
            skill=0, power=2, day=0)
LATENT = dict(learning=95, innovation=100, adaptation=95)


def archive():
    return Player(10000, 'B', dict(technology_history=[dict(technology=TECH, day=0, event='invent')]),
                  0, 'retired')


def assert_condition_gates():
    p = Player(2, 'B', dict(id=2, skill=[90, 90, 90], latent=LATENT), 0, 'first')
    q = archive()
    assert revive_step(p, [p,q], 'old', 0, 2) == 'studying'
    assert revive_step(p, [p,q], 'old', 0, 2) == 'studying'
    assert p.ability['revival_study']['old']['sessions'] == 1
    p.rest_until = 14
    assert revive_step(p, [p,q], 'old', 7, 2) == 'paused'
    assert p.fatigue == .10
    p.rest_until = 0
    p.injured_until = 14
    assert revive_step(p, [p,q], 'old', 7, 2) == 'paused'
    p.injured_until = 0
    active_holder = Player(3, 'B', dict(technologies=[TECH]), 0, 'first')
    assert revival_sources(p, [p,q,active_holder]) == {}
    assert revive_step(p, [p,q,active_holder], 'old', 7, 2) == 'closed'
    assert p.fatigue == .10
    assert revival_sources(p, [p, Player(4,'B',dict(technologies=[TECH]),0,'retired')]) == {}
    p.ability['skill'][0] = 40
    assert revival_sources(p, [p,q]) == {}
    p.ability['skill'][0] = 90
    p.ability['technologies'] = [dict(TECH,id='same-slot')]
    assert revival_sources(p, [p,q]) == {}
    q.role = 'P'
    p.ability['technologies'] = []
    assert revival_sources(p, [p,q]) == {}


def assert_live_progress():
    fixture=advance_days(new(42,teams=2,games=(30, 30)),1)
    focus=next(p for p in fixture['partial']['players'] if p['role']=='B')
    focus['ability'].update(latent=LATENT,skill=[90.,90.,90.],technologies=[],technology_history=[])
    focus['injured_until']=0
    fixture['focus']=focus['id']
    fixture['partial']['players'].append(vars(archive()))
    fixture['seed']=next(n for n in range(200) if Random(f'DBE-revival:{n}:21:{focus["id"]}:old').random()<.15)
    solo=Bridge()
    solo.restore({'auto':json.dumps(fixture)})
    assert solo.revival_candidates()['candidates'][0]['source']['player']==10000
    snapshot=deepcopy(solo.state)
    solo.revival_candidates()
    assert solo.state==snapshot
    solo.act(dict(op='study_revival',id='old'))
    assert solo.state['season_training']['technique']=='old'
    split=Bridge()
    split.restore(deepcopy(solo.slots))
    for _ in range(3):
        solo.act(dict(op='advance',days=7))
    for _ in range(21):
        split.act(dict(op='advance',days=1))
    assert split.state==solo.state
    assert 'season_training' not in solo.state
    notice=next(n for n in solo.view()['notifications'] if n['event'].get('event')=='revive')
    assert notice['event']['technology']['inventor']==10000 and notice['event']['day']==21
    learned=solo.view()['player']['ability']['technologies'][-1]
    assert learned['id']=='old' and learned['revived_by']==focus['id']
    result=technology_lineage(solo.state['partial']['players'],'old')['entries'][0]
    assert result['status']=='active' and result['observed_holders']==2
    assert result['events'][-1]['source']==dict(kind='invent',day=0,player=10000)
    reloaded=Bridge()
    reloaded.restore(deepcopy(solo.slots))
    assert reloaded.technique_lineage('old')==solo.technique_lineage('old')
    assert all(t['id']!='old' for t in reloaded.revival_candidates()['candidates'])
    print('Revival: 3 weekly sessions, original inventor retained, ages 1→22 match for daily and weekly saves')


def assert_npc_selection():
    p = Player(2, 'B', dict(id=2, skill=[90, 90, 90], latent=LATENT), 0, 'first')
    q = archive()
    seed = next(s for s in range(13) if (p.id+s+2027) % 13 == 0)
    assert npc_study(p, [p,q], 42, 42, seed, 2027) is None
    p.ability['mentor_history'] = [dict(partner=q.id, gain=.5)]
    assert npc_study(p, [p,q], 35, 35, seed, 2027) is None
    assert npc_study(p, [p,q], 42, 42, seed, 2027) == 'old'
    assert npc_study(p, [p,q], 49, 49, seed, 2027) == 'old'
    assert npc_study(p, [p,q], 112, 112, seed, 2027) is None
    assert revive_step(p, [p,q], 'old', 42, seed) == 'studying'
    p.rest_until = 56
    assert revive_step(p, [p,q], 'old', 49, seed) == 'paused'
    assert p.ability['revival_study']['old']['sessions'] == 1


def assert_npc_world_replay():
    with redirect_stdout(StringIO()), patch('match.injury_probability', return_value=0):
        first = run(42, 2, (65, 62), stop_day=1)
        player = next(p for p in first['players'] if p['role']=='B' and p['id']%13==7)
        player_id = player['id']
        player['ability'].update(latent=LATENT, skill=[90.] * 3, technologies=[],
                                 technology_history=[],
                                 mentor_history=[dict(partner=10000, gain=.5, day=1)],
                                 season_event_log=[dict(kind='coach_focus', year=2027, accepted=False)])
        player['injured_until'] = 0
        peer = next(p for p in first['players'] if p['role']=='B' and p['club']==player['club'] and p['id']!=player_id)
        peer['ability']['technologies']=[dict(TECH,id='wholly-current',skill=1)]
        peer['ability']['season_event_log']=[dict(kind='coach_focus',year=2027,accepted=False)]
        first['players'].append(vars(archive()))
        seed = next(s for s in range(500)
                    if (player_id+s+2027) % 13 == 0
                    and Random(f'DBE-revival:{s}:56:{player_id}:old').random()<.15)
        attempted = []
        def trace(learner, teacher, day, rng_seed):
            attempted.append((learner.id,day))
            return transmit(learner,teacher,day,rng_seed)
        with patch('integrated.transmit', side_effect=trace):
            with_study = run(seed, 2, (65, 62), resume=deepcopy(first), stop_day=57)
        assert (player_id,42) not in attempted
        split = run(seed, 2, (65, 62), resume=deepcopy(first), stop_day=47)
        assert run(seed, 2, (65, 62), resume=split, stop_day=57) == with_study
        after = next(p for p in with_study['players'] if p['id']==player_id)['ability']
        assert after['revival_study']['old']['sessions'] == 3
        assert after['technology_history'][-1]['event']=='revive'
        focused = run(seed, 2, (65, 62), resume=first, stop_day=57, focus=player_id)
        focus_ability = next(p for p in focused['players'] if p['id']==player_id)['ability']
        assert all(r['event']!='revive' for r in focus_ability.get('technology_history', []))


if __name__ == '__main__':
    assert_condition_gates()
    assert_npc_selection()
    assert_npc_world_replay()
    assert_live_progress()
