"""Career evidence derives from committed observations, without changing simulation."""
import json

from browser_bridge import Bridge
from career_info import comparison, competition, goals, public_player
from checkpoint import new
from daily_checkpoint import advance_days
from offseason import finish
from player_store import Player
from technology import teachable, transmit


def focus(state):
    players = (state.get('offseason', {}).get('result') or state.get('partial') or state)['players']
    return next(row for row in players if row['id'] == state['focus'])


def snapshots_and_training():
    state = advance_days(new(42, teams=2, games=(35, 31)), 1, True)
    state['focus'] = next(
        p['id'] for p in state['partial']['players']
        if p['role'] == 'B' and p['ability']['profile']['entry_route'] != '不明'
    )
    state['season_training'] = dict(id=state['focus'], plan='sprint')
    assert comparison(Player(**focus(state)), 2027, 1)['month'] is None
    bulk = advance_days(state, 30, True)
    split = state
    for count in (6, 7, 7, 10):
        split = advance_days(json.loads(json.dumps(split)), count, True)
    assert bulk == split
    p = Player(**focus(bulk))
    first = comparison(p, 2027, 31)
    sprint = first['practice']['sprint']
    assert 0 < sprint['sessions'] <= 30
    assert 0 < sprint['gains']['speed']
    assert abs(first['month']['speed'] - sprint['gains']['speed']) < .001
    assert first['year'] is None and first['month']['skill0'] == 0
    historical = finish(advance_days(bulk, 4, True))
    observed = advance_days(historical, 31, True)
    view = Bridge().restore({'auto': json.dumps(observed)})
    growth = view['career_info']['growth']
    assert growth['year'] is not None and 2027 in {
        int(y) for y in focus(observed)['ability']['career_observations']
    }
    assert 'career_observations' not in view['player']['ability']
    assert 'career_observations' not in public_player(focus(observed))['ability']


def roster_and_targets():
    own = Player(1, 'B', dict(skill=[70]*3, profile={'name':'Protagonist'}), 0, 'farm',
                 records={'2027:first': {'1B': 1998, '2B': 1}, '2027:farm': {'1B': 90}})
    first = Player(2, 'B', dict(skill=[72]*3, profile={'name':'Reference'}), 0, 'first')
    injured = Player(3, 'B', dict(skill=[90]*3), 0, 'farm', injured_until=11)
    different_role = Player(4, 'P', dict(skill=[40]*3), 0, 'farm')
    different_club = Player(5, 'B', dict(skill=[40]*3), 1, 'farm')
    view = competition(own, [own, first, injured, different_role, different_club], 10)
    assert view['rank'] == view['total'] == 1 and view['reference']['score_gap'] == -6
    assert next(x for x in goals(own) if x['key']=='hits2000')['remaining'] == 1
    own.records['2027:first']['HR'] = 1
    assert not any(x['key']=='hits2000' for x in goals(own))
    own.league = 'retired'
    assert competition(own, [own, first], 10) is None


def technique_preview():
    p = Player(1, 'P', dict(id=1, skill=[90]*3, traits={'potential': 'normal'}), 0, 'first')
    q = Player(2, 'P', dict(id=2, skill=[90]*3), 0, 'first')
    legendary = dict(id='A', name='A', legendary=True, skill=0, power=5, requirements=[(0,90)])
    ordinary = dict(id='B', name='B', skill=1, power=2, difficulty=.00001)
    q.ability['technologies'] = [legendary, ordinary]
    assert teachable(p,q,0) == [ordinary]
    assert 'latent' not in p.ability, 'preview must not mutate an old save'
    result = transmit(p,q,0,42)
    assert result is not None and result['id'] == 'B'
    assert teachable(p,q,0) == []
    p.ability['latent']['learning'] = 95
    assert teachable(p,q,0) == [legendary]
    p.rest_until = 1
    assert teachable(p,q,0) == []


if __name__ == '__main__':
    snapshots_and_training()
    roster_and_targets()
    technique_preview()
    print('Career information regression passed (observation checkpoints, real training, roster, goals, technique preview)')
