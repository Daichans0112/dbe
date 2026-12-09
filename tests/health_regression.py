"""Health and availability checks against the extracted engine bundle."""
from copy import deepcopy
import json
import math
from unittest.mock import patch

from browser_bridge import Bridge
from emergency import plan
from health import (available, fatigue_limit, fatigue_score, injury_deadline,
                    injury_probability, repeated_exposure_probability)
from integrated import run
from league_config import LeagueConfig
from match import season_steps
from mentoring import candidates, session
from player_store import Player, Store
from roster import make, POSITIONS
from season_events import condition
from technology import research, transmit
from training import daily
import random


def check_threshold():
    for role in ('B', 'P'):
        limit = fatigue_limit(role)
        just_below = math.nextafter(limit, 0)
        assert fatigue_score(role, just_below) == 99
        assert injury_probability(role, just_below, 0) < 1
        for durability in (-2, 0, 2):
            assert injury_probability(role, limit, durability) == 1
        player = dict(role=role, league='first', ability={'dur': 0}, fatigue=limit)
        view = condition(player, 0)
        assert view['fatigue'] == view['injury_risk_percent'] == 100
        assert view['injury_risk_basis'] == ('game' if role == 'B' else 'appearance')
        assert injury_deadline(5, role, 0, .65, 0) == 7
        deadline = injury_deadline(5, role, limit, .65, 0)
        assert limit - (deadline - 6) * .65 <= .65 * limit


def check_risk_and_clearance():
    for role in ('B', 'P'):
        player = dict(role=role, league='first', fatigue=fatigue_limit(role),
                      ability={'dur': 0, 'recovery': 50}, injured_until=6, rest_until=9)
        estimate = condition(player, 4)
        assert estimate['status'] == 'injured' and estimate['rest_days'] == 5
        assert estimate['recovery_estimate_days'] > 0
        assert estimate['repeat_risk_percent'] == 100
        assert not estimate['estimate_available']
        assert condition(player, 6)['status'] == 'resting'
        assert condition(player, 9)['status'] == 'normal'
        assert condition(player, 9, offseason=True)['recovery_estimate_days'] is None
        entity = Player(42, role, player['ability'], 0, 'first', injured_until=6, rest_until=9)
        assert [available(entity, day) for day in (5, 6, 8, 9)] == [False, False, False, True]
        assert Store.loads(Store([entity]).dumps()).players[42] == entity
    assert repeated_exposure_probability(.25, 0) == 0
    assert math.isclose(repeated_exposure_probability(.25, 3), 1 - .75**3)
    assert repeated_exposure_probability(1, 3) == 1


def check_unavailable_training():
    for field in ('injured_until', 'rest_until'):
        p = Player(1, 'B', {'skill': [20, 20, 20]}, 0, 'first', **{field: 4})
        q = Player(2, 'B', {'skill': [80, 80, 80]}, 0, 'first')
        before = deepcopy((p, q))
        daily(p, 'contact', 3, 143)
        research(p, 3, 42)
        session(p, q, 3, 42)
        session(q, p, 3, 42)
        transmit(p, q, 3, 42)
        transmit(q, p, 3, 42)
        assert (p, q) == before
        assert candidates(q, [p, q], 3) == []
        assert available(p, 4)
        store = Store([p])
        try:
            store.record(p.id, 'first', 3, 2027, {'G': 1}, 0, 0)
        except ValueError:
            pass
        else:
            raise AssertionError('unavailable appearance was recorded')
    legacy = json.loads(store.dumps())
    legacy['players'][0].pop('rest_until')
    legacy['players'][0].pop('previous_fatigue')
    assert Store.loads(json.dumps(legacy)).players[1].rest_until == 0


def check_emergency():
    def roster(start, league):
        return [Player(i, 'B', {'skill': [i] * 3}, 0, league)
                for i in range(start, start + 13)]
    first, farm = roster(1, 'first'), roster(14, 'farm')
    for p in first[:5]:
        p.injured_until = 3
    farm[-1].rest_until = 3
    swaps = plan(first, farm, 0, 'B')
    assert len(swaps) == 1
    for i, j in swaps:
        assert not available(first[i], 0) and available(farm[j], 0)
    for p in farm[:5]:
        p.rest_until = 3
    assert plan(first, farm, 0, 'B') == []


def check_match_availability():
    roster = [{'B': [make(random.Random(j), j, POSITIONS[j % 9]) for j in range(13)]}
              for _ in range(2)]
    # Standalone positional fallback cannot return an injured player.
    for club in roster:
        club['P'] = [make(random.Random(j), j+13, 'C') for j in range(13)]
    checkpoint = {}
    steps = season_steps(config=LeagueConfig(2, 2), roster=roster, checkpoint=checkpoint)
    next(steps)
    checkpoint['teams'][0]['bi'][0] = 3
    checkpoint['teams'][0]['pi'] = [3] * 13
    checkpoint['teams'][0]['pi'][12] = 0
    _, teams = next(steps)
    assert 0 not in teams[0]['line']
    assert teams[0]['last'][12] == 1
    assert all(day != 1 for day in teams[0]['last'][:12])
    assert list(steps) == []
    # No legal side: advance schedule with a forfeit and no individual stats.
    checkpoint = {}
    steps = season_steps(config=LeagueConfig(2, 2), checkpoint=checkpoint)
    next(steps)
    home, away = checkpoint['teams']
    home['bi'][:5] = [4] * 5
    previous = deepcopy((home['B'], away['B'], home['P'], away['P']))
    next(steps)
    assert home['forfeit_losses'] == away['forfeit_wins'] == 1
    assert (home['B'], away['B'], home['P'], away['P']) == previous
    assert list(steps) == []
    double = {}
    steps = season_steps(config=LeagueConfig(2, 2), checkpoint=double)
    next(steps)
    for t in double['teams']:
        t['bi'][:5] = [4] * 5
    next(steps)
    assert all(t['no_contests'] == 1 for t in double['teams'])
    assert list(steps) == []


def check_integrated_recovery():
    partial = run(seed=42, teams=2, games=(9, 8), stop_day=1)
    # Force nine selectable batters, one at the guaranteed injury threshold.
    club = partial['rosters']['first'][0]['B']
    players = {p['id']: p for p in partial['players']}
    for pid in club[9:]:
        players[pid]['rest_until'] = 5
    pid = club[0]
    players[pid]['fatigue'] = fatigue_limit('B') + 1
    resumed = run(seed=42, teams=2, games=(9, 8), resume=partial, stop_day=2)
    p = next(p for p in resumed['players'] if p['id'] == pid)
    assert p['last_played'] == 1 and p['injured_until'] > 2
    recovered = run(seed=42, teams=2, games=(9, 8), resume=resumed, stop_day=3)
    p2 = next(p for p in recovered['players'] if p['id'] == pid)
    assert p2['last_played'] == 1 and p2['fatigue'] < p['fatigue']


def check_bridge_rest():
    for role in ('B', 'P'):
        b = Bridge()
        start = b.act(dict(op='new', seed=42, role=role))
        b.act(dict(op='season_training', plan='analysis'))
        view = b.act(dict(op='rest', days=7))
        assert view['condition']['status'] == 'resting'
        assert view['condition']['rest_days'] == 7
        assert not view['condition']['estimate_available'] and not view['mentor_options']
        slots = json.loads(json.dumps(b.slots))
        with patch('integrated.research', wraps=research) as investigated:
            after = b.act(dict(op='advance', days=7))
        assert all(c.args[0].id != start['player']['id'] for c in investigated.call_args_list)
        assert after['player']['records'] == start['player']['records']
        assert after['player']['ability'].get('latent') == start['player']['ability'].get('latent')
        assert after['season_training'] == 'analysis'
        assert after['condition']['status'] == 'normal'
        c = Bridge()
        c.restore(slots)
        for _ in range(7):
            c.act(dict(op='advance', days=1))
        assert c.state == b.state
        b.act(dict(op='rest', days=3))
        b.act(dict(op='rest', days=0))
        assert b.view()['condition']['rest_days'] == 0
        # A persisted recovery-oriented plan from an older save becomes timed rest.
        c.state['season_training'] = dict(id=start['player']['id'], plan='rest')
        migrated = c.act(dict(op='advance', days=1))
        assert migrated['condition']['rest_days'] == 6
        assert migrated['season_training'] == 'balanced'


if __name__ == '__main__':
    checks = (check_threshold, check_risk_and_clearance, check_unavailable_training, check_emergency,
              check_match_availability, check_integrated_recovery, check_bridge_rest)
    for check in checks:
        check()
        print(f'PASS {check.__name__}')
