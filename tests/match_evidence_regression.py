"""Exact milestones use actual official appearances and survive a save boundary."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json

from browser_bridge import Bridge, current_players
from career_archive import archive_entry
from career_story import milestones
from daily_checkpoint import advance_days
from match_evidence import MatchEvidence
from player_store import Player


def match_events(state):
    return [event for event in state['events'] if event['event'].startswith('match_')]


def kinds(events):
    return [event['event'] for event in events]


def fixture_cases():
    batter = Player(17, 'B', {'match_signed_year': 2031}, 0, 'farm',
                    records={'2027:first': {'G': 2, '1B': 1}, '2031:farm': {'G': 0}})
    evidence = MatchEvidence(batter)
    assert evidence.record(2032, 1, 'farm', {'G': 0}) == []
    assert kinds(evidence.record(2032, 3, 'farm', {'G': 1})) == ['match_competitive_return']
    batter.records['2032:farm'] = {'G': 1}
    restored = MatchEvidence(batter)
    assert restored.record(2032, 7, 'farm', {'G': 1}) == []
    events = restored.record(2032, 21, 'first', {'G': 1, 'HR': 1})
    assert kinds(events) == ['match_first_home_run', 'match_first_team_return']
    assert events[-1]['signed_year'] == 2031 and events[-1]['day'] == 21
    assert restored.record(2032, 22, 'first', {'G': 1, 'HR': 1}) == []
    exhibit = archive_entry(vars(batter), events)
    assert kinds([moment['event'] for moment in exhibit['moments']]) == kinds(events)
    assert exhibit['distinctions'][0]['key'] == 'unsigned_first_team_return'

    pitcher = Player(76, 'P', {'match_signed_year': 2031}, 0, 'first',
                     records={'2029:farm': {'G': 12, 'K': 40}, '2030:first': {'G': 0}})
    evidence = MatchEvidence(pitcher)
    assert evidence.record(2031, 1, 'farm', {'G': 1}) == []
    firsts = evidence.record(2032, 4, 'first', {'G': 1, 'K': 2, 'W': 1})
    assert kinds(firsts) == ['match_first_win', 'match_first_team_debut', 'match_competitive_return']
    assert archive_entry(vars(pitcher), firsts)['distinctions'] == []
    pitcher.records['2032:first'] = {'G': 1, 'K': 2, 'W': 1}
    marks = milestones(vars(pitcher), firsts)
    assert sum(mark['label'] == '一軍初登板' for mark in marks) == 1
    assert next(mark for mark in marks if mark['label'] == '一軍初登板')['day'] == 4
    assert not any('day' in mark for mark in milestones(vars(pitcher), []))


def replay(role):
    bridge = Bridge()
    bridge.step(dict(op='new', seed=509, teams=2, games=(36, 30), role=role))
    initial = bridge.state
    assert initial['career_match_evidence'] == 1
    assert match_events(initial) == []
    old = deepcopy(initial)
    old.pop('career_match_evidence')

    def advance_to(state, target, split):
        while state['partial']['day'] < target:
            days = min(split, target-state['partial']['day'])
            state = advance_days(json.loads(json.dumps(state)), days, True)
        return state

    bulk = advance_to(initial, 20, 20)
    resumed = advance_to(initial, 20, 1)
    baseline = advance_to(old, 20, 7)
    assert bulk == resumed
    new_events = match_events(bulk)
    assert 'match_first_appearance' in kinds(new_events), (role, new_events)
    assert not match_events(baseline)
    assert all(1 <= event['day'] <= 20 and event['league'] in ('first', 'farm') for event in new_events)
    assert len(kinds(new_events)) == len(set(kinds(new_events)))
    assert any(row['records'] for row in current_players(bulk) if row['id'] == bulk['focus'])
    bulk.pop('career_match_evidence')
    bulk['events'] = [event for event in bulk['events'] if event not in new_events]
    assert bulk == baseline
    return kinds(new_events)


if __name__ == '__main__':
    fixture_cases()
    with redirect_stdout(StringIO()):
        batting, pitching = (replay(role) for role in ('B','P'))
    print('Match firsts from live games:', batting, pitching)
    print('Two actual roles, replay/option invariance, signed/played/top-team return and archive passed')
