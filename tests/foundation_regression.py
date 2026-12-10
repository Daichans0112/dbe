"""Falsifiable development, effective rating, retention and replay checks."""
import json
import random
from copy import deepcopy

from awakening import candidates, commit
from browser_bridge import Bridge
from career import exit_probabilities
from economy_policy3 import projected
from player_store import Player
from roster import make
from roster_policy import choose_pitcher_swap
from technology import effective
from training import daily
from traits import develop, initialize_traits


def player():
    a = make(random.Random(77), 1, 'C')
    a['age'] = 18
    initialize_traits(a, random.Random(9))
    a.update(skill=[35.] * 3, talent=[75.] * 3, peak=30)
    return Player(1, 'B', a, 0, 'first')


def training_trial(policy, veteran=False):
    balanced = player()
    if policy:
        balanced.ability['foundation_policy'] = policy
    if veteran:
        balanced.ability.update(age=35, skill=[75.] * 3, talent=[78.] * 3)
    focused = deepcopy(balanced)
    for y in range(2027, 2032):
        for day in range(143):
            daily(focused, 'contact', (y-2027)*365+day, 143)
        focused.fatigue = 0
        for p in (balanced, focused):
            develop(p, random.Random(y), y)
            assert 'training_credit' not in p.ability
    return balanced.ability['skill'], focused.ability['skill']


before = training_trial(0)
after = training_trial(1)
veteran = training_trial(1, veteran=True)
assert before[1][0] < before[0][0], before
assert after[0][0] < after[1][0] < after[0][0] + 3, after
assert veteran[0][0] < veteran[1][0] < 75, veteran
assert after[0][1:] == after[1][1:] and veteran[0][1:] == veteran[1][1:]
p = player()
assert effective(dict(skill=[115, 100, 50])) == [100, 100, 50]
a = p.ability
a.update(foundation_policy=1, skill=[115, 100, 99],
         technologies=[dict(skill=2, power=4, legendary=True),
                       dict(skill=1, power=4)])
assert effective(a) == [115, 100, 103]
assert ('skill_breakthrough', 1) in candidates(a, a['age'], a['peak'])
commit(a, 2027, 'skill_breakthrough', 1, random.Random(8))
assert a['talent'][1] == a['skill'][1] > 106

p.role = 'P'
a.update(age=30, skill=[40.] * 3, peak=29)
p.records = {'2031:first': dict(G=25, GS=25, O=450)}
def risk(war):
    return exit_probabilities(p, 2031, {1: war}, retirement_policy=2)[1]

near = [risk(w) for w in (1.999, 2)]
assert 0 < near[1] < near[0] < near[1] + .001
a.update(peak=40, talent=[150.] * 3)
assert risk(2) == near[1]
p.records.clear()
assert risk(2) > near[0]

p.records = {f'{y}:first': dict(G=25, GS=25, O=450) for y in range(2029, 2032)}
def forecast(values):
    return projected(p, 2031, 143, {(y, 1): v for y,v in zip(range(2029, 2032),values)},
                     100, 509, 0, 1, 1)[0]
assert forecast([0, 1, 3]) > forecast([3, 1, 0])

first = [deepcopy(p) for _ in range(4)]
farm = [deepcopy(p) for _ in range(4)]
for group, scores in ((first, [42, 60, 70, 70]), (farm, [42, 59, 40, 40])):
    for q, score in zip(group, scores):
        q.ability['skill'] = [score] * 3
assert choose_pitcher_swap(first, farm, 14, 2) == (0, 1)
farm[1].injured_until = 15
assert choose_pitcher_swap(first, farm, 14, 2) is None

for policy in (0, 1):
    bridge = Bridge()
    bridge.step(dict(op='new',seed=509,teams=2,games=(36,30),economy_policy=3,foundation_policy=policy))
    bridge.step(dict(op='season_training',plan='contact'))
    saved = {'auto': json.dumps(bridge.state)}
    bridge.step(dict(op='advance',days=7))
    restored = Bridge()
    restored.restore(saved,present=False)
    for _ in range(7):
        restored.step(dict(op='advance',days=1))
    assert restored.state == bridge.state
    state = restored.state
    assert state.get('foundation_policy',0) == policy
    assert {p['ability'].get('foundation_policy',0) for p in state['partial']['players']} == {policy}

print(dict(training_before=before, training_after=after, veteran=veteran, release_near_two=near))
