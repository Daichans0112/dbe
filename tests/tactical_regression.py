"""Temporary tactical career choices reach the same lineups and matches for all players."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO

from integrated import run
from player_store import Player
from positioning import assign
from roster import POSITIONS
from season_events import offer, resolve
from tactic_events import TACTICS, active, offer_candidates


def match(seed, state=None, end=1):
    with redirect_stdout(StringIO()):
        return run(seed, teams=2, games=(40, 36), resume=state, stop_day=end)


def install(state, player_id, kind, **details):
    player = next(p for p in state['players'] if p['id'] == player_id)
    player['ability']['event_tactic'] = dict(kind=kind, until=25, **details)
    return player


def selection_tests():
    event_fixtures = {
        'protect_catcher': ('B', {'G': 20, 'FCH': 60}, {'pos': 'C'}, 70),
        'running_red_light': ('B', {'CS': 6, 'SB': 2}, {}, 0),
        'short_start': ('P', {'GS': 5}, {}, 30),
        'save_trial': ('P', {'G': 15, 'HLD': 5}, {}, 0),
        'zone_trial': ('P', {'BB': 12, 'O': 50}, {}, 0),
        'secondary_position': ('B', {'G': 30}, {'pos': 'SS', 'apt': {'SS': 70, '2B': 68}}, 0),
    }
    assert event_fixtures.keys() == TACTICS.keys() - {
        'relief_return', 'late_advance', 'two_out_power', 'hold_runner',
        'groundball_escape', 'productive_contact', 'open_base_escape'}
    for kind, (role, row, ability, fatigue) in event_fixtures.items():
        identity = dict(id=1, role=role, club=0, league='first', records={'2027:first': row},
                        ability=dict(age=27, skill=[60]*3, talent=[61]*3, **ability),
                        fatigue=fatigue/(4 if role == 'P' else 6))
        assert kind not in dict(offer_candidates(dict(identity, records={}), 2027, fatigue))
        event = offer(identity, 40, 2027, expanded=True)
        assert event['kind'] == kind
        accepted = Player(**deepcopy(identity))
        declined = Player(**deepcopy(identity))
        assert resolve(accepted, event, 2027, True)['effect']['days'] == TACTICS[kind][1]
        assert active(accepted.ability, 40)['kind'] == kind
        assert not active(accepted.ability, 40+TACTICS[kind][1])
        assert resolve(declined, event, 2027, False)['effect'] is None
        assert not active(declined.ability, 40)


def lineup_tests():
    players = [Player(i, 'B', {'skill': [60]*3, 'apt': {p: 50 for p in POSITIONS}},
                      0, 'first') for i in range(9)]
    baseline = assign(players, 40)
    catcher = players[baseline[0]]
    catcher.ability['event_tactic'] = dict(kind='protect_catcher', until=45)
    assert assign(players, 40)[0] != catcher.id
    assert assign(players, 45) == baseline
    alternate = players[baseline[1]]
    alternate.ability['event_tactic'] = dict(kind='secondary_position', until=45, position='2B')
    assert assign(players, 40)[2] == alternate.id
    assert assign(players, 40, rest=False) == baseline


def match_tests():
    seed = 42
    start = match(seed)
    identities = start['rosters']['first'][0]
    with_policy = deepcopy(start)
    for pid in identities['B']:
        install(with_policy, pid, 'running_red_light')
    pitcher_ids = identities['P']
    for pid in pitcher_ids[:6]:
        install(with_policy, pid, 'short_start')
    save_candidate = install(with_policy, pitcher_ids[-1], 'save_trial')
    zoned = install(with_policy, pitcher_ids[7], 'zone_trial')
    control = match(seed, deepcopy(start), 9)
    actual = match(seed, deepcopy(with_policy), 9)
    assert actual == match(seed, match(seed, deepcopy(with_policy), 4), 9)
    before = start['league_states']['first']['teams'][0]
    expected = control['league_states']['first']['teams'][0]
    team = actual['league_states']['first']['teams'][0]
    def attempts(t):
        return sum(row.get('SB',0) + row.get('CS',0) for row in t['B'])
    assert attempts(expected) > attempts(before)
    assert attempts(team) == attempts(before)
    assert team['closer'] == len(pitcher_ids)-1
    assert set(team['short_starts']) == set(range(6))
    assert team['p'][7][0] < expected['p'][7][0]
    assert team['p'][7][2] > expected['p'][7][2]

    def starter_workload(table):
        return sum(sum(row.get(key,0) for key in ('BB','K','HR','1B','2B','3B','OUT','DP','SF','ROE'))
                   for row in table['P'][:6])
    assert starter_workload(team) < starter_workload(expected)
    assert save_candidate['id'] != zoned['id']
    print(f"starter BF {starter_workload(expected)} -> {starter_workload(team)}")
    print(f"steal attempts during sample {attempts(expected)-attempts(before)} -> 0")


if __name__ == '__main__':
    selection_tests()
    lineup_tests()
    match_tests()
    print('PASS six tactical offers, selected roles, measured game effects and replay')
