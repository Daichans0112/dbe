"""Review the implemented catalog and exercise committed rare-evidence flow."""
from collections import defaultdict
from copy import deepcopy
from random import Random
import re
import subprocess
from pathlib import Path

from annual_projects import PROJECTS as ANNUAL
from browser_bridge import Bridge
from career_archive import archive_entry
from notifications import queue, remaining
from player_store import Player
from season_events import COPY, PROJECTS as MIDSEASON, legacy_offer, resolve
from tactic_events import TACTICS
from traits import EVENTS, develop


class ScenarioDraw(Random):
    """Select a named legacy annual branch while following the real effects code."""

    def __init__(self, kind):
        super().__init__(0)
        self.kind = kind

    def shuffle(self, rows):
        rows.sort(key=lambda row: row[0] != self.kind)

    def random(self):
        return .001

    def gauss(self, mu, sigma):
        return mu


def runtime_catalog():
    groups = (set(COPY), set(EVENTS), set(ANNUAL))
    assert len(set.union(*groups)) == sum(map(len, groups)) == 60
    assert len(COPY) == len(MIDSEASON) + len(TACTICS) + 6
    effect_shapes = defaultdict(list)
    for kind, (role, target, _chance, _success, gain, cost) in EVENTS.items():
        effect_shapes[(role, target, gain > 0, cost)].append(kind)
    collisions = [group for group in effect_shapes.values() if len(group) > 1]
    print(f'{len(COPY)} midseason, {len(EVENTS)} legacy offseason, {len(ANNUAL)} annual projects')
    print('Legacy shared effect shapes:', collisions)
    print('Shared midseason training plans:',
          {method: sorted(kind for kind, project in MIDSEASON.items() if project[1] == method)
           for method in sorted({row[1] for row in MIDSEASON.values()})})


def legacy_fallbacks():
    base = dict(id=7, role='B', club=0, league='first',
                ability=dict(age=27, skill=[60.] * 3, talent=[65.] * 3))
    cases = {
        'recovery': (dict(fatigue=5), {}),
        'promotion_preparation': (dict(league='farm'), {}),
        'career_adaptation': ({}, dict(age=35)),
        'potential_development': ({}, dict(talent=[65, 80, 65])),
        'technical_research': ({}, dict(technologies=[{'id':'known'}])),
        'coach_focus': ({}, {}),
    }
    assert cases.keys() == COPY.keys() - MIDSEASON.keys() - TACTICS.keys()
    for kind, (player_delta, ability_delta) in cases.items():
        player = deepcopy(base)
        player.update(player_delta)
        player['ability'].update(ability_delta)
        event = legacy_offer(player, 40, 2027)
        assert event['kind'] == kind
        yes = Player(**deepcopy(player))
        # Current expanded offers are timed, while old saved choices lack duration.
        event['duration'] = 3 if event['plan'] == 'rest' else 14
        assert resolve(yes, event, 2027, True)['effect']['days'] == event['duration']
        if event['plan'] == 'rest':
            assert yes.rest_until == 43
        else:
            assert yes.ability['event_training']['until'] == 54
        no = Player(**deepcopy(player))
        assert resolve(no, event, 2027, False)['effect'] is None
        assert not no.rest_until and 'event_training' not in no.ability
    print('Six legacy midseason triggers, timed effects, and declines verified')


def annual_branches():
    starters = {}
    for role in ('B', 'P'):
        starters[role] = Bridge().act(dict(op='new', seed=42, role=role))['player']
    for kind, (role, field, _chance, _success, gain, cost) in EVENTS.items():
        fixture = deepcopy(starters['P' if role == 'P' else 'B'])
        fixture['injured_until'] = 144
        fixture['form'] = -4
        ability = fixture['ability']
        ability.update(age=25, peak=26, pos='C', skill=[55.] * 3, talent=[65.] * 3,
                       turning_points=[], dur=0., apt={'C': 55.},
                       field=55., speed=55., recovery=55., stamina=55., arm=55.)
        player = Player(**deepcopy(fixture))
        event = develop(player, ScenarioDraw(kind), 2027)[0]
        assert event['event'] == kind and event['success']
        before, after = event['before'], event['after']
        if field.startswith('s') and field[1:].isdigit():
            i = int(field[1:])
            delta = after['skill'][i] - before['skill'][i]
        elif field == 'catcher':
            delta = after['apt']['C'] - before['apt']['C']
        else:
            delta = after[field] - before[field]
        assert delta * gain > 0, (kind, delta)
        if cost:
            i = int(cost[1:])
            assert after['skill'][i] - before['skill'][i] == -2
        if gain > 0:
            declined = develop(Player(**deepcopy(fixture)), ScenarioDraw(kind), 2027,
                               {f"{fixture['id']}:{kind}": 'decline'})[0]
            assert declined['outcome'] == 'declined' and declined['after'] == declined['before']
    print('25 legacy branches committed real changes; optional declines and trades verified')


def ledger_and_museum():
    b = Bridge()
    view = b.act(dict(op='new', seed=42, role='B'))
    pid = view['player']['id']
    old = deepcopy(b.state)
    after = deepcopy(old)
    player = deepcopy(view['player'])
    old['events'].extend(dict(id=pid + 1, year=2027) for _ in range(8))
    after['events'] = deepcopy(old['events'])
    day = 365
    after['events'].extend(
        (dict(id=pid, year=2027, day=day, event='awakening', outcome='secret',
              secret=dict(kind='skill_breakthrough', gain=6)),
         dict(id=pid, year=2027, day=day, event='no_offer_retire')))
    technique = dict(id='x', name='Seam', legendary=True, day=364, skill=0, power=1.2)
    player['ability']['technology_history'] = [dict(event='learn', day=364, technology=technique)]
    queue(old, after, view['player'], player)
    ids = [note['id'] for note in after['notifications']]
    assert ids == ['career:0', 'career:9', 'career:10', f'technology:{pid}:0'], ids
    assert [note['id'] for note in archive_entry(player, after['events'])['moments']] == ids
    after['notifications'] = remaining(after, ids[1:])
    assert [note['id'] for note in after['notifications']] == ['career:0']
    print('Awakening, retirement and legendary evidence preserve ledger order and acknowledgement')


def ui_aptitude():
    html = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
    notice = re.search(r'function noticeDetails\(.*?(?=function showNotifications\()', html, re.S).group()
    script = """
const assert=require('node:assert/strict');
let state={player:{role:'P'}};
const eventLabels={catcher_training:'捕手練習'};
""" + notice + """
const details=noticeDetails({kind:'career',event:{event:'catcher_training',year:2027,outcome:'success',
 before:{apt:{C:45},skill:[10,15,50]},after:{apt:{C:47},skill:[11,15,50]}}},'B').details;
assert.ok(details.some(line=>line.includes('守備適性 C +2.00')));
assert.ok(details.some(line=>line.includes('コンタクト +1.00')));
"""
    subprocess.run(['node', '-e', script], check=True)
    print('Career reveal displays actual fielding delta and archived player role')


if __name__ == '__main__':
    runtime_catalog()
    legacy_fallbacks()
    annual_branches()
    ledger_and_museum()
    ui_aptitude()
