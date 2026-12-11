"""A decision crosses the match, checkpoint, roster and career presentation boundaries."""
import json
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from career_story import milestones, mentors
from career_turning_points import ENCOUNTER, TRIAL, opportunities, trial_pair
from daily_checkpoint import advance_days
from player_store import Player


def prepared():
    b = Bridge()
    with redirect_stdout(StringIO()):
        b.step(dict(op='new', seed=509, teams=4, games=(84, 70)))
        b.step(dict(op='advance',days=1))
    row = next(p for p in current_players(b.state) if p['id'] == b.state['focus'])
    assert row['league'] == 'farm'
    return b, row


def trial_offer(b):
    return dict(key='season:2027', event='season_coach_offer', kind=TRIAL, plan='trial',
                day=b.state['partial']['day'], duration=21, details=dict(target=10))


def restore(state):
    b = Bridge()
    b.restore({'auto':json.dumps(state)}, present=False)
    return b


def player(state, player_id):
    return next(p for p in current_players(state) if p['id'] == player_id)


def trial_replay():
    b, focus = prepared()
    b.state['season_offer'] = trial_offer(b)
    b.state['offer_year'] = 2027
    assert restore(b.state).view()['choices'][0]['kind'] == TRIAL
    declined = restore(b.state)
    declined.step(dict(op='choose',key='season:2027',decision='decline'))
    assert TRIAL not in player(declined.state, focus['id'])['ability']
    b.step(dict(op='choose',key='season:2027',decision='accept'))
    assert b.view()['career_trial']['played'] == 0
    target = deepcopy(b.state)
    prior_farm = focus['records'].get('2027:farm',{}).get('G',0)
    once = advance_days(target, 21, True)
    chunk = advance_days(target, 3, True)
    split = advance_days(restore(chunk).state, 18, True)
    assert once == split
    after = player(once, focus['id'])
    close = next(e for e in once['events'] if e.get('event') == 'first_team_trial_end')
    assert close['played'] == after['records']['2027:first']['G'] == 10, close
    assert after['records'].get('2027:farm',{}).get('G',0) == prior_farm
    assert after['league'] == 'farm' and not after['ability'].get(TRIAL)
    assert once['partial']['day'] == 11
    before_appearance = milestones(focus, [])
    assert all('一軍' not in row['label'] for row in before_appearance)
    assert any(row['label']=='一軍初出場' for row in milestones(after, []))
    for club in range(4):
        for league in ('first','farm'):
            assert sum(p['club']==club and p['role']=='B' and p['league']==league
                       for p in current_players(once)) == 13
    blocked = restore(target)
    player(blocked.state, focus['id'])['rest_until'] = 30
    end = advance_days(blocked.state, 30, True)
    close = next(e for e in end['events'] if e.get('event') == 'first_team_trial_end')
    assert close['played'] == 0

    fatigued = restore(target)
    player(fatigued.state, focus['id'])['fatigue'] = 14
    next_day = advance_days(fatigued.state, 1, True)
    held = player(next_day, focus['id'])
    assert held['ability'][TRIAL]['played'] == 0

    illegal = restore(target)
    p = player(illegal.state, focus['id'])
    p['ability'][TRIAL]['played'] = 11
    try:
        restore(illegal.state)
    except ValueError:
        pass
    else:
        raise AssertionError('impossible persisted trial was accepted')


def encounter_and_eligibility():
    b,row = prepared()
    p = Player(**row)
    day = b.state['partial']['day']
    peers = [Player(**x) for x in current_players(b.state) if x['club']==p.club and x['role']=='B']
    p.records['2027:farm'] = dict(G=15)
    p.records['2026:farm'] = dict(G=15)
    ordinary = dict(key='season:2027',event='season_coach_offer',kind='coach_focus',plan='contact',day=day)
    teacher = next(x for x in peers if x.league=='first')
    teacher.ability['skill'][0]=min(100,p.ability['skill'][0]+20)
    teacher.records['2027:first']=dict(G=1)
    p.ability['mentor_history']=[dict(day=0,partner=teacher.id,partner_name='恩師',skill=0,gain=1)]
    with patch('career_turning_points.Random') as rng:
        rng.return_value.random.return_value=0
        assert opportunities(ordinary,p,peers,509,2027,day,(84,70))['kind']==TRIAL
        p.records['2026:first']=dict(G=1)
        assert opportunities(ordinary,p,peers,509,2027,day,(84,70))==ordinary
        del p.records['2026:first']
        p.ability['season_event_log']=[dict(kind=TRIAL,year=2024)]
        offer=opportunities(ordinary,p,peers,509,2027,day,(84,70))
        assert offer['kind']==ENCOUNTER and offer['details']['partner']==teacher.id and offer['details']['known']

    # Use the selected real player's identity and the actual mentoring engine.
    row['ability']['mentor_history']=p.ability['mentor_history']
    b.state['season_offer']=offer
    b.state['offer_year']=2027
    b.step(dict(op='choose',key=offer['key'],decision='accept'))
    assert b.view()['career_project']['mentor']==offer['details']['name']
    with patch('integrated.session',wraps=__import__('mentoring').session) as session:
        finish=advance_days(restore(b.state).state,24,True)
    assert session.call_count>=3
    done=next(e for e in finish['events'] if e['event']=='first_team_mentor_end')
    assert done['partner']==teacher.id and 'event_training' not in player(finish,p.id)['ability']
    people=mentors(player(finish,p.id)['ability'])
    assert any(person['id']==teacher.id and person['gains'][0]>=1 for person in people)


if __name__=='__main__':
    trial_replay()
    encounter_and_eligibility()
    print('Career turning points: actual lineups, split replay, rest, retention limits and mentor workflow passed')
