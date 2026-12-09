"""Provenance, healthy weekly practice and exact save/resume for archive study."""
from copy import deepcopy
import json
from random import Random

from browser_bridge import Bridge
from daily_checkpoint import advance_days
from checkpoint import new
from lineage import technology_lineage
from player_store import Player
from revival import revival_sources, revive_step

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


if __name__ == '__main__':
    assert_condition_gates()
    assert_live_progress()
