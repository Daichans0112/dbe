"""Exercise actual first-team pitching deployments and career-stage mutations."""
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from career_turning_points import TRIAL, REBUILD, opportunities, mentor_breakthrough, debut_insight
from career_turning_points_regression import player, restore
from daily_checkpoint import advance_days
from pitch_trial import TARGETS, offer_role
from player_store import Player


def pitching_fixture(mode):
    b=Bridge()
    with redirect_stdout(StringIO()):
        b.step(dict(op='new',seed=509,role='P',teams=4,games=(84,70)))
        b.step(dict(op='advance',days=1))
    row=player(b.state,b.state['focus'])
    assert row['league']=='farm'
    row['ability']['skill']=[x+5 for x in row['ability']['skill']]
    row['ability']['stamina']=65
    starts,relief=TARGETS[mode]
    b.state['offer_year']=2027
    b.state['season_offer']=dict(key='season:2027',event='season_coach_offer',kind=TRIAL,plan='trial',
        day=1,duration=32,details=dict(target=starts+relief,start_target=starts,relief_target=relief,mode=mode))
    return b,row


def pitch_replay(mode):
    b,row=pitching_fixture(mode)
    pid=row['id']
    b=restore(b.state)
    b.step(dict(op='choose',key='season:2027',decision='accept'))
    start=b.state
    one=advance_days(start,32,True)
    split=advance_days(restore(advance_days(start,3,True)).state,29,True)
    assert one==split,mode
    event=next(e for e in one['events'] if e.get('event')=='first_team_trial_end' and e['id']==pid)
    row=player(one,pid)
    first=row['records']['2027:first']
    assert (event['starts'],event['relief'])==(first.get('GS',0),first['G']-first.get('GS',0))
    target_start,target_relief=TARGETS[mode]
    assert (0<event['starts']<=target_start if target_start else event['starts']==0),event
    assert (0<event['relief']<=target_relief if target_relief else event['relief']==0),event
    for club in range(4):
        for league in ('first','farm'):
            assert sum(p['club']==club and p['role']=='P' and p['league']==league for p in current_players(one))==13
    print(mode,event['starts'],event['relief'],event['reason'])
    return start,pid


def blocked_pitching(start,pid):
    for flag in ('rest_until','injured_until'):
        b=restore(start)
        p=player(b.state,pid)
        p[flag]=35
        assert not player(advance_days(b.state,32,True),pid)['records'].get('2027:first')
    # A matching roster exchange represents promotion before the next first-team game.
    b=restore(start)
    p=player(b.state,pid)
    rosters=b.state['partial']['rosters']
    first,farm=[rosters[level][p['club']]['P'] for level in ('first','farm')]
    j=farm.index(pid)
    departing=player(b.state,first[0])
    first[0],farm[j]=farm[j],first[0]
    departing['league'],p['league']='farm','first'
    result=advance_days(b.state,1,True)
    assert any(e['id']==pid and e.get('reason')=='promotion' for e in result['events'])
    assert TRIAL not in player(result,pid)['ability']


def transferred_pitcher(start,pid):
    b=restore(start)
    p=player(b.state,pid)
    clubs=b.state['partial']['rosters']['farm']
    old=p['club']
    new=(old+1)%len(clubs)
    a,c=clubs[old]['P'],clubs[new]['P']
    j=a.index(pid)
    other=player(b.state,c[j])
    a[j],c[j]=c[j],a[j]
    p['club'],other['club']=new,old
    result=advance_days(b.state,1,True)
    assert any(e['id']==pid and e.get('reason')=='transfer' for e in result['events'])
    assert TRIAL not in player(result,pid)['ability']


def career_effects():
    b,_=pitching_fixture('mixed')
    p=Player(**player(b.state,b.state['focus']))
    p.records={'2026:first':{'G':15},'2027:farm':{'G':10}}
    p.form=-2
    ordinary=dict(key='season:2027',event='season_coach_offer',kind='coach_focus',plan='control',day=35)
    with patch('career_turning_points.Random') as rng:
        rng.return_value.random.return_value=0
        rng.return_value.uniform.return_value=5
        event=debut_insight(p,2027,34,509)
        assert event['day']==35 and event['gain']==2
        route=p.ability['profile']['entry_route']
        p.ability['profile']['entry_route']='不明'
        assert debut_insight(p,2027,34,509) is None
        p.ability['profile']['entry_route']=route

        assert opportunities(ordinary,p,[],509,2027,35,(84,70),policy=2)['kind']==REBUILD
        coach=Player(**next(q for q in current_players(b.state) if q['role']=='P' and q['league']=='first' and q['club']==p.club))
        p.ability['skill']=[40.,45.,55.]
        p.ability['talent']=[42.,55.,60.]
        coach.ability['skill']=[70.,47.,57.]
        with patch('career_turning_points.teaching',return_value=80):
            effect=mentor_breakthrough(p,coach,dict(sessions=2,start=14,name='Mentor'),35,509)
            assert effect==dict(axis=0,gain=5.,talent_gain=3.)
            assert mentor_breakthrough(p,coach,dict(sessions=1,start=14,name='Mentor'),35,509) is None
    staff=[Player(**q) for q in current_players(b.state) if q['role']=='P' and q['league']=='first' and q['club']==p.club]
    p.ability['skill']=[95.]*3
    p.ability['stamina']=60
    assert offer_role(p,staff,1,10,0)=='mixed'
    p.ability['stamina']=45
    assert offer_role(p,staff,1,10,10)=='relief'


if __name__=='__main__':
    for mode in TARGETS:
        start,pid=pitch_replay(mode)
    blocked_pitching(start,pid)
    transferred_pitcher(start,pid)
    career_effects()
    print('Pitch plans, replay, availability, promotion and career effects passed')
