"""Contract risk should be continuous, versioned and driven by career evidence."""
from contextlib import redirect_stdout
from io import StringIO
from math import isclose

from career import exit_probabilities, simulate
from player_store import Player
from retirement import farm_benchmarks


def player(age, *, tenure=None, role='B', score=35, peak=None, talent=None,
           history=None, records=None):
    profile = {} if tenure is None else {'entry_year': 2035 - tenure + 1}
    ability = dict(age=age, skill=[score] * 3, profile=profile)
    if peak is not None:
        ability.update(peak=peak, talent=[talent] * 3)
    if history is not None:
        ability['ability_history'] = history
    return Player(1, role, ability, 0, 'farm', records=records or {})


def risk(p, policy=2, benchmark=None, season_days=143):
    return exit_probabilities(p, 2035, {}, retirement_policy=policy,
                              benchmark=benchmark, season_days=season_days)[1]


def test_contract_evidence():
    age_curve = [risk(player(age)) for age in (21, 22, 23, 24, 25)]
    assert isclose(risk(player(23),1) / risk(player(22),1), 5)
    assert all(isclose(b-a,.07) for a,b in zip(age_curve, age_curve[1:]))
    assert risk(player(22,tenure=1)) == risk(player(23,tenure=1))
    assert risk(player(26,tenure=1)) < risk(player(26,tenure=5))
    assert risk(player(26,tenure=5,peak=34,talent=66)) < risk(player(26,tenure=5))
    improving = player(26,tenure=5,peak=34,talent=39,history=[(2033,30),(2034,35)])
    plateau = player(26,tenure=5,peak=34,talent=39,history=[(2033,35),(2034,35)])
    assert risk(improving) < risk(plateau)
    assert risk(player(36,tenure=15,peak=32,talent=90)) == risk(player(36,tenure=15))
    assert exit_probabilities(player(35),2035,{1:2.0},retirement_policy=2)==(0,0)
    assert exit_probabilities(player(40),2035,{1:2.0},retirement_policy=2)==(.015,0)
    for role, good, poor in (
        ('B', dict(G=20,HR=8,OUT=40,BB=11), dict(G=20,HR=2,OUT=45,BB=3)),
        ('P', dict(G=20,R=3,O=70), dict(G=20,R=15,O=70)),
    ):
        qualified = player(26,role=role,records={'2035:farm':good})
        weaker = player(26,role=role,records={'2035:farm':poor})
        field = farm_benchmarks([qualified,weaker],2035)
        assert isclose(risk(qualified,benchmark=field[role]),risk(weaker,benchmark=field[role])*.4)
        assert risk(qualified,benchmark=field[role]) < risk(qualified)
        tiny = player(26,role=role,records={'2035:farm':dict(good,G=1)})
        assert risk(tiny,benchmark=field[role]) == risk(tiny)
        assert risk(tiny,benchmark=field[role],season_days=2) == risk(tiny)
        expired = player(26,role=role,records={'2032:farm':good})
        assert risk(expired,benchmark=field[role]) == risk(expired)


def test_roster_and_replay():
    with redirect_stdout(StringIO()):
        a=simulate(2,42,2,(30,28),retirement_policy=2)
        b=simulate(2,42,2,(30,28),retirement_policy=2)
        legacy=simulate(2,42,2,(30,28),retirement_policy=1)
    assert a==b
    for world in (a,b,legacy):
        for club in (0,1):
            for league in ('first','farm'):
                for role in ('B','P'):
                    assert sum(p['club']==club and p['league']==league and p['role']==role
                               for p in world['players'])==13
    assert all('entry_year' not in p['ability']['profile'] for p in legacy['players'])
    entered=[p for p in a['players'] if p['id']>104]
    assert entered and all(p['ability']['profile']['entry_year'] in (2028,2029) for p in entered)


if __name__=='__main__':
    test_contract_evidence()
    test_roster_and_replay()
    print('PASS continuous contract pressure, context, talent and deterministic roster conservation')
