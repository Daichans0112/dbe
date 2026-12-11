"""Exercise eligibility, actual effects, replay and legacy compatibility."""
import copy
import json
from random import Random
from types import SimpleNamespace

from awakening import INSIGHT, PAST_LIFE, IMMORTAL, SECOND_ORIGIN, awaken, candidates, commit
from health import injury_probability
from technology import can_inherit, learning_power, research
from traits import AXES, develop


def ability(age, peak=28, **overrides):
    value = dict(id=4, age=age, peak=peak, skill=[80.] * 3, talent=[85.] * 3,
                 dur=.7, speed=72., stamina=72., recovery=75., field=70., arm=70.,
                 catching=70., pos='C', traits={axis: 'normal' for axis in AXES},
                 latent={'learning': 72., 'innovation': 72., 'adaptation': 72.})
    value.update(overrides)
    return value


def special(a, age):
    return {kind for kind, index in candidates(a, age, a['peak']) if index is None}


def check_gates():
    young = ability(19)
    assert special(young, 19) == {'genius_awakening'}
    assert special(young, 20) == {'genius_awakening', INSIGHT, PAST_LIFE}
    assert special(young, 28) == {'genius_awakening', INSIGHT, PAST_LIFE, IMMORTAL}
    assert SECOND_ORIGIN not in special(young, 30)
    assert SECOND_ORIGIN in special(young, 31)
    fragile = ability(31, traits={'body': 'glass', 'potential': 'limited'})
    assert IMMORTAL not in special(fragile, 31)
    assert 'genius_awakening' not in special(fragile, 25)
    low = ability(32, skill=[54.] * 3, recovery=69.999)
    outcomes = special(low, 32)
    assert IMMORTAL not in outcomes and SECOND_ORIGIN not in outcomes
    latent = dict(learning=54.99, innovation=90., adaptation=90.)
    assert INSIGHT not in special(ability(23, latent=latent), 23)
    assert PAST_LIFE not in special(ability(23, latent=latent), 23)
    weak = ability(42, skill=[10.] * 3, talent=[10.] * 3, dur=-1.,
                   latent=dict(learning=20., innovation=20., adaptation=20.))
    assert candidates(weak, 42, weak['peak']) == []


def check_effects():
    rng = Random(7)
    player = ability(25, skill=[94., 80., 80.], talent=[94., 85., 85.])
    changes = commit(player, 2027, 'skill_breakthrough', 0, rng)['changes']
    assert player['skill'][0] == player['talent'][0] == 100
    assert changes['skill'] == dict(index=0, before=94, after=100)
    assert changes['talent'] == changes['skill']

    player = ability(25, talent=[90., 85., 85.])
    record = commit(player, 2027, 'potential_breakthrough', 0, rng)
    assert player['talent'][0] == 100 and player['skill'][0] == 80
    assert record['gain'] == 10

    player = ability(25, talent=[98., 85., 85.])
    record = commit(player, 2027, 'genius_awakening', None, rng)
    assert player['traits']['potential'] == 'genius' and record['origin'] == 'normal'
    assert player['talent'] == [100., 93., 93.] and record['gain'] == 18

    player = ability(31)
    initial_risk = injury_probability('B', 8., player['dur'])
    record = commit(player, 2027, IMMORTAL, None, rng)
    assert record['changes']['durability'] == dict(before=.7, after=1.5)
    assert injury_probability('B', 8., player['dur']) < initial_risk

    for age, duration in ((34, 4), (35, 3), (39, 3), (40, 2)):
        player = ability(age)
        record = commit(player, 2027, SECOND_ORIGIN, None, rng)
        assert record['changes']['peak'] == dict(before=28, after=age+duration, starting_age=age)
        assert player['second_origin_until'] == age+duration

    player = ability(25)
    qualified_tech = {'legendary': True, 'requirements': [(0, 75), (2, 75)]}
    assert not can_inherit(player, qualified_tech)
    base_power = learning_power(player)
    commit(player, 2027, PAST_LIFE, None, rng)
    assert learning_power(player) == 2*base_power and can_inherit(player, qualified_tech)
    player['skill'][0] = 10.
    assert not can_inherit(player, qualified_tech)


def check_effect_in_simulation():
    # Equal underlying draws. Suppress further awakenings so changes are attributable.
    base = ability(38, turning_points=[], legacy=[], secret_awakenings=[dict(kind='legacysave')])
    control = copy.deepcopy(base)
    treated = copy.deepcopy(base)
    commit(treated, 2027, IMMORTAL, None, Random(1))
    for a in (control, treated):
        a['profile'] = {'birth_year': 1989}
    for a in (control, treated):
        player = SimpleNamespace(id=a['id'], ability=a, role='B', league='first',
                                 injured_until=0, form=0)
        develop(player, Random(5), 2027)
    assert min(treated['skill']) > min(control['skill'])

    # Matched independent invention draws. Keep innate innovation below legendary gate.
    counts = []
    for awakened in (False, True):
        inventions = 0
        for key in range(3000):
            a = ability(24, id=key, latent=dict(learning=72, innovation=72, adaptation=72))
            if awakened:
                commit(a, 2027, INSIGHT, None, Random(7))
            player = SimpleNamespace(id=key, role='B', league='first', injured_until=-1, ability=a)
            inventions += research(player, 0, 42) is not None
        counts.append(inventions)
    assert counts[0] > 0 and counts[1] > counts[0], counts
    print(f'INSIGHT_MATCHED_AUDIT pairs=3000 normal={counts[0]} awakened={counts[1]}')


def check_determinism():
    base = ability(25)
    seen = set()
    for key in range(1000):
        a = copy.deepcopy(base)
        p = SimpleNamespace(id=key, ability=a)
        mirror = SimpleNamespace(id=key, ability=json.loads(json.dumps(a)))
        result = awaken(p, 2027, 25, 28)
        assert result == awaken(mirror, 2027, 25, 28)
        assert p.ability == mirror.ability
        if result:
            seen.add(result['secret'].get('name', result['secret']['kind']))
            assert awaken(p, 2028, 26, 28) is None
    assert seen == {'skill_breakthrough', 'potential_breakthrough',
                    'genius_awakening', INSIGHT, PAST_LIFE}


if __name__ == '__main__':
    check_gates()
    check_effects()
    check_effect_in_simulation()
    check_determinism()
    print('Awakening eligibility, effects and replay checks passed')
