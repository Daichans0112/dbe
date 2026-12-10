"""Contract ledger, competing offers and single-commit offseason boundaries."""
import argparse
import json
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from checkpoint import new
from contract_market import stage
from contracts import MINIMUM, contract, economic_value, forecast, initialize, room, validate
from daily_checkpoint import advance_days
from offseason import finish
from player_store import Player


def checkpoint():
    state = advance_days(new(42, 2, (36, 30)), 1, True)
    players = [Player(**row) for row in current_players(state)]
    state.update(focus=players[0].id, economy_policy=1, economy=initialize(state, players))
    return state


def budgets_and_matching():
    state = checkpoint()
    year, players = state['next_year'], [Player(**row) for row in current_players(state)]
    focus = players[0]
    partial = state['economy']
    for terms in partial['active'].values():
        terms['salary'] = MINIMUM
    partial['active'][str(focus.id)] = contract(focus.id, focus.club, year, 90, 3, 'reserve')
    partial['clubs'][focus.club]['cap'] = 345
    awards = {'war': {}}
    with patch('career.exit_probabilities', side_effect=lambda p, *_, **__: (0, int(p.id == focus.id))):
        limited = stage(state, players, awards)
        assert str(focus.id) not in limited['openings'], 'guarantee plus minimum replacement does not fit'
        partial['clubs'][focus.club]['cap'] = 350
        released = stage(state, players, awards)
        assert released['economy']['dead'] == [partial['active'][str(focus.id)]]
        assert str(focus.id) in released['openings']
        assert min(room(released['economy'], year + 1).values()) >= 0

    state = checkpoint()
    p, q = (next(p for p in players if p.club == c and p.role == 'B' and p.league == 'first') for c in (0, 1))
    p.ability['skill'] = q.ability['skill'] = [90., 90., 90.]
    state['economy']['service'][str(p.id)] = 6
    state['economy']['service'][str(q.id)] = 6
    with patch('career.exit_probabilities', return_value=(0, 0)):
        planned = stage(state, players, awards)
        same = stage(dict(state,focus=q.id), list(reversed(players)), awards)
    assert planned == same
    assert planned['rights'][str(p.id)] == 'fa' == planned['rights'][str(q.id)]
    assert len(set(planned['signed'].values())) == len(planned['signed'])
    assert all(planned['terms'][k]['end'] > year + 1 for k in (str(p.id), str(q.id)))
    assert min(room(planned['economy'], year + 1).values()) >= 0

    assert economic_value(20) > economic_value(10) > economic_value(0) == MINIMUM
    assert economic_value(-5) == MINIMUM
    unavailable = next(player for player in players if player.id not in (p.id, q.id))
    unavailable.injured_until = (year + 1 - 2027) * 365 + 36
    with patch('career.exit_probabilities', return_value=(0, 0)):
        blocked = stage(state, players, awards)
    assert str(unavailable.id) in blocked['openings'] and str(unavailable.id) not in blocked['signed']
    options = (p, year, 36, {}, 70, 42, 0, 1)
    peak = forecast(*options, available=1)[0]
    assert peak > 0 and forecast(*options, available=0)[0] == 0
    assert forecast(*options, available=0.5)[0] == 0.5 * peak


def replay_transaction():
    state = checkpoint()
    frozen = json.loads(json.dumps(state))
    bulk = advance_days(state, 36, True)
    split = state
    for n in (1, 7, 7, 7, 7, 7):
        if not split.get('offseason'):
            split = advance_days(json.loads(json.dumps(split)), n, True)
    assert state == frozen and bulk == split
    plan = bulk['offseason']['market']
    assert plan['terms']
    before = {row['id']: row for row in current_players(bulk)}
    focus = next(int(k) for k in plan['signed'])
    bulk['focus'] = focus
    # Stage preview normally prepares the real focus at season close.
    from offseason import _pending
    bulk['offseason']['market_pending'] = _pending(bulk, focus)
    bridge = Bridge()
    bridge.restore({'auto':json.dumps(bulk)})
    cloned = Bridge()
    cloned.restore(bridge.slots)
    assert bridge.view() == cloned.view()
    for carrier in (bridge, cloned):
        while carrier.view()['choices']:
            choice = carrier.view()['choices'][0]
            carrier.act(dict(op='choose',key=choice['key'],decision='decline'))
        carrier.act(dict(op='finish'))
    assert bridge.state == cloned.state
    after = current_players(bridge.state)
    assert len(bridge.state['history']) == 1
    for row in after:
        if row['id'] in before:
            assert row['ability']['age'] == before[row['id']]['ability']['age'] + (row['league'] != 'retired')
    validate(bridge.state['economy'], [Player(**p) for p in after], 2028, 2)

    old = deepcopy(bridge.state)
    for error in ('duplicate vacancy', 'out-of-range term'):
        corrupt = deepcopy(bulk)
        market = corrupt['offseason']['market']
        first, second = list(market['signed'])[:2]
        if error == 'duplicate vacancy':
            market['signed'][second] = market['signed'][first]
        else:
            market['terms'][first]['end'] = 10**9
            market['economy']['active'][first]['end'] = 10**9
        try:
            bridge.restore({'auto':json.dumps(corrupt)})
        except ValueError:
            assert bridge.state == old
        else:
            raise AssertionError(f'accepted {error}')

    chosen = Bridge()
    chosen.restore({'auto': json.dumps(bulk)})
    chosen.act(dict(op='market_retire'))
    assert chosen.view()['contracts']['retiring']
    restarted = Bridge()
    restarted.restore(chosen.slots)
    result = restarted.act(dict(op='finish'))
    assert result['player']['league'] == 'retired'
    assert str(focus) not in restarted.state['economy']['active']
    assert any(n['event']['event'] == 'voluntary_retire' for n in result['notifications'])
    print('Contract market boundary and replay checks passed (104 players, 36/30 days)')


def standard_world():
    bridge = Bridge()
    view = bridge.act(dict(op='new', seed=509, role='P'))
    for _ in range(2):
        while not view['offseason']:
            for choice in view['choices']:
                view = bridge.act(dict(op='choose',key=choice['key'],decision='decline'))
            view = bridge.act(dict(op='advance',days=200))
        snapshot = bridge.slots
        clone = Bridge()
        clone.restore(snapshot)
        assert clone.view() == view
        start = len(clone.state['events'])
        while clone.view()['choices']:
            choice = clone.view()['choices'][0]
            view = clone.act(dict(op='choose',key=choice['key'],decision='decline'))
        view = clone.act(dict(op='finish'))
        bridge = clone
        economy = bridge.state['economy']
        assert len(economy['active']) == 624
        validate(economy, [Player(**p) for p in current_players(bridge.state)], view['year'], 12)
        counts = Counter(e['event'] for e in bridge.state['events'][start:] if e['event'].startswith('contract_') or e['event'] in ('transfer','release','no_offer_retire','voluntary_retire'))
        print('Standard contract season',view['year'] - 1,dict(counts),
              'minimum budget room',min(room(economy,view['year']).values()),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--standard', action='store_true')
    args = parser.parse_args()
    if args.standard:
        standard_world()
    else:
        budgets_and_matching()
        replay_transaction()
