"""Regression for queued reveals across a coaching choice, save and reload."""
from copy import deepcopy
from random import Random
from unittest.mock import patch

from browser_bridge import Bridge
from career_archive import archive_entry
from notifications import queue


def focus(state):
    return next(p for p in state['partial']['players'] if p['id'] == state['focus'])


def discoveries(state, days, _, *, share_archive=False):
    updated = deepcopy(state)
    updated['partial']['day'] += days
    ability = focus(updated)['ability']
    # Two committed entries can be acquired/replaced in one advance. The
    # retired predecessor is part of lineage history but not a new discovery.
    for index, kind in enumerate(('invent', 'predecessor', 'learn')):
        technique = dict(id=f't{index}', name=f'Technique {index}', skill=0,
                         power=1.5, day=updated['partial']['day']-1, teacher_name='Mentor')
        ability.setdefault('technology_history', []).append(
            dict(event=kind, day=technique['day'], technology=technique))
    return updated


def check_choice_and_reload():
    b = Bridge()
    entry = b.act(dict(op='new', seed=42, role='B'))['notifications']
    assert len(entry) == 1 and entry[0]['event']['event'] == 'rookie'
    b.act(dict(op='ack_notices', ids=[entry[0]['id']]))
    pid = b.state['focus']
    trigger = Random(f'offer:42:2027:{pid}').randint(25, 65)
    b.state['partial']['day'] = trigger - 1
    with patch('browser_bridge.advance_days', side_effect=discoveries):
        view = b.act(dict(op='advance', days=7))
    assert len(view['choices']) == 1 and len(view['notifications']) == 2
    first, second = view['notifications']
    assert first['id'] != second['id']
    assert [n['event']['event'] for n in view['notifications']] == ['invent', 'learn']

    c = Bridge()
    restored = c.restore(dict(b.slots))
    assert restored['notifications'] == view['notifications']
    chosen = c.act(dict(op='choose', key=view['choices'][0]['key'], decision='decline'))
    assert not chosen['choices'] and chosen['notifications'] == view['notifications']
    try:
        c.act(dict(op='ack_notices', ids=['invalid']))
    except ValueError:
        pass
    else:
        raise AssertionError('invalid notice ID accepted')
    assert c.view()['notifications'] == view['notifications']
    c.act(dict(op='ack_notices', ids=[first['id']]))
    assert c.view()['notifications'] == [second]
    c.act(dict(op='ack_notices', ids=[second['id']]))
    assert not Bridge().restore(dict(c.slots))['notifications']


def check_career_provenance():
    state = dict(focus=7, events=[])
    new = dict(focus=7, events=[
        dict(id=1, year=2027, event='awakening', outcome='secret'),
        dict(id=7, year=2027, event='form_rebuild', outcome='success'),
        dict(id=7, year=2027, event='awakening', outcome='secret'),
    ])
    previous = dict(ability={'achievements': {'known': {}}})
    player = deepcopy(previous)
    player['ability']['achievements']['milestone'] = dict(
        key='milestone', year=2027, day=28, name='Title', evidence='Recorded achievement')
    queue(state, new, previous, player)
    assert [n['id'] for n in new['notifications']] == ['title:7:milestone', 'career:1', 'career:2']
    assert new['notifications'][0]['event']['evidence'] == 'Recorded achievement'
    queue(new, new, player, player)
    assert len(new['notifications']) == 3


def check_split_notification_order():
    empty = dict(focus=7, events=[])
    before = dict(ability={})
    middle = dict(ability={'achievements': {'early': dict(year=2027, day=10)}})
    after = deepcopy(middle)
    after['ability']['technology_history'] = [
        dict(event='invent', day=12, technology=dict(id='late'))
    ]
    whole = deepcopy(empty)
    queue(empty, whole, before, after)
    one = deepcopy(empty)
    queue(empty, one, before, middle)
    two = deepcopy(one)
    queue(one, two, middle, after)
    assert whole['notifications'] == two['notifications']
    assert [n['kind'] for n in two['notifications']] == ['title', 'technology']


def check_lifecycle_museum():
    b = Bridge()
    view = b.act(dict(op='new', seed=42, role='P'))
    player = view['player']
    pid = player['id']
    assert b.archive()[0]['moments'][0]['event']['id'] == pid
    old = deepcopy(b.state)
    current = deepcopy(old)
    current['events'].extend([
        dict(event='release', year=2028, id=pid),
        dict(event='rookie', year=2028, id=pid+1),
        dict(event='no_offer_retire', year=2028, id=pid),
        dict(event='awakening', year=2028, day=300, id=pid, outcome='secret'),
    ])
    candidate = deepcopy(player)
    candidate['ability']['technology_history'] = [
        dict(event='learn', day=28, technology=dict(legendary=True)),
        dict(event='invent', day=29, technology=dict(legendary=False)),
    ]
    queue(old, current, player, candidate)
    assert [n['event'].get('event') for n in current['notifications']] == [
        'rookie', 'learn', 'invent', 'awakening', 'no_offer_retire']
    museum = archive_entry(candidate, current['events'])
    assert [m['event']['event'] for m in museum['moments']] == [
        'rookie', 'learn', 'awakening', 'no_offer_retire']
    assert Bridge().restore(b.slots)['notifications'] == view['notifications']


if __name__ == '__main__':
    check_choice_and_reload()
    check_career_provenance()
    check_split_notification_order()
    check_lifecycle_museum()
    print('PASS batched acquisition, coaching choice, save/reload and acknowledgement')
    print('PASS career provenance, NPC exclusion and split ordering')
