"""Legendary techniques affect matched games and preserve lineage evidence."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import random
from unittest.mock import patch

import match
from league_config import LeagueConfig
from lineage import technology_lineage
from roster import make
from technology import LEGENDARY, bonus, matchup_effect


def technique(role, skill, name, requirements):
    secondary = next(index for index, _ in requirements if index != skill)
    return dict(id=f'{role}-{skill}', name=name, legendary=True, skill=skill,
                power=5, effects={str(skill): 5, str(secondary): 2.5})


def test_match_routes():
    rng = random.Random(93)
    rosters = [
        {role: [dict(make(rng, i, 'C'), skill=[65]*3, field=62, arm=62, catching=62)
                for i in range(13)] for role in ('B', 'P')}
        for _ in range(2)
    ]
    # The same seed and abilities are used in every pair. Observations are
    # fixtures for wiring and deterministic outcomes, not rate calibration.
    def run(roster, phase):
        frames = []
        def observe(batter, pitcher, context):
            effect = matchup_effect(batter, pitcher, context)
            if any(effect):
                frames.append(effect)
            return effect
        steps = match.season_steps(
            seed=784, roster=roster, config=LeagueConfig(2, 30),
            environment={'competition': phase},
        )
        with patch.object(match, 'matchup_effect', side_effect=observe), redirect_stdout(StringIO()):
            _, first_day = next(steps)
            ratings = deepcopy({key: first_day[0][key]
                                for key in ('b', 'p', 'field', 'catching', 'throwing', 'arm')})
            try:
                while True:
                    next(steps)
            except StopIteration as end:
                return ratings, end.value, len(frames)

    base_ratings, base, _ = run(rosters, 'domestic')
    _, international_base, _ = run(rosters, 'international')
    assert base == international_base
    for role, catalog in LEGENDARY.items():
        for skill, name, requirements in catalog:
            t = technique(role, skill, name, requirements)
            trained = deepcopy(rosters)
            for p in trained[0][role]:
                p['technologies'] = [t]
            ratings, game, triggers = run(trained, 'domestic')
            assert game['teams'] != base['teams'], name
            if skill < 3:
                assert triggers > 0, name
                assert ratings['b' if role == 'B' else 'p'][0][skill] > base_ratings['b' if role == 'B' else 'p'][0][skill]
                assert all(ratings[k] == base_ratings[k] for k in ('field', 'catching', 'throwing', 'arm'))
            else:
                assert triggers == 0, name
                assert ratings['b'] == base_ratings['b'], name
                assert ratings['p'] == base_ratings['p'], name
                for channel, key in enumerate(('catching', 'throwing', 'field'), 3):
                    delta = bonus({'technologies':[t]}, channel)/15
                    assert abs(ratings[key][0] - base_ratings[key][0] - delta) < 1e-12, (name,key)
                assert abs(ratings['arm'] - base_ratings['arm'] - bonus({'technologies':[t]}, 4)/15) < 1e-12
                field = sum((Counter(p) for p in game['teams'][0]['B']), Counter())
                assert field['FCE']+field['FTE']==field['FE']
            print(role, name, 'matched games 30; contextual plate appearances', triggers)
    precision = technique('P', *LEGENDARY['P'][-1])
    assert matchup_effect([], [precision], {'late_close': True}) == [-.375, 0, -.25, 0, 0, .3]
    assert matchup_effect([], [precision], {'late_close': True, 'international': True}) == [-.75, 0, -.50, 0, 0, .60]
    assert matchup_effect([precision], [], {'international': True}) == [0.]*6


def test_lineage():
    source = dict(id='origin', name='Old', day=4, inventor=1)
    child = dict(id='child', name='New', day=50, inventor=1, parent='origin')
    def world_player(pid, league, club, owned, records):
        return dict(id=pid, league=league, club=club,
                    ability=dict(technologies=owned, technology_history=records))
    def archive(technology, event, day):
        return dict(technology=technology, event=event, day=day)
    players = [
        world_player(1, 'retired', 3, [child],
                     [archive(source, 'invent', 4), archive(source, 'predecessor', 50), archive(child, 'invent', 50)]),
        world_player(2, 'first', 1, [child],
                     [archive(dict(child, teacher=1, teacher_name='inventor'), 'learn', 61)]),
        world_player(3, 'farm', 2, [child], []),  # legacy save without acquisition record
    ]
    original = deepcopy(players)
    family = technology_lineage(players, 'child')
    assert players == original and len(family['entries']) == 2
    current, predecessor = family['entries']
    assert current['status'] == 'active' and current['active_clubs'] == 2
    assert current['observed_holders'] == 3 and len(current['retired_holders']) == 1
    assert current['events'][-1] == dict(player=2, day=61, kind='learn', teacher=1, teacher_name='inventor')
    assert predecessor['status'] == 'archived_only' and predecessor['observed_holders'] == 1
    assert technology_lineage(players, 'origin')['entries'] == family['entries']
    assert len(technology_lineage([players[0]], 'child')['entries'][0]['retired_holders']) == 1
    unknown_origin = {**child, 'parent':'missing'}
    incomplete = technology_lineage([world_player(4,'first',4,[unknown_origin],[])], 'child')
    assert incomplete['entries'][-1] == dict(id='missing', status='undocumented')
    print('lineage: invention, improvement, replacement, transfer, retirement, and incomplete-history cases passed')


if __name__ == '__main__':
    test_match_routes()
    test_lineage()
