"""HOME competition uses the same played games, standings and finals as the engine."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from unittest.mock import patch

import integrated
from browser_bridge import Bridge, current_players
from daily_checkpoint import advance_days
from league_config import LeagueConfig, schedule
from team_competition import summary


def without_team_games(state):
    result=deepcopy(state)
    for league in result.get('partial',{}).get('league_states',{}).values():
        league.pop('team_games',None)
    if result.get('offseason'):
        result['offseason']['result'].pop('team_games',None)
    return result


def test_pennant():
    from team_competition import pennant_state
    leader=dict(club=0,W=87,L=51)
    second=dict(club=1,W=76,L=62)
    assert pennant_state(leader,[leader,second],5)=='locked'
    assert pennant_state(second,[leader,second],5)=='eliminated'
    tied=dict(club=1,W=82,L=56)
    assert pennant_state(leader,[leader,tied],5)=='open'
    assert pennant_state(leader,[leader,tied],0) is None


def run():
    test_pennant()
    b=Bridge()
    b.step(dict(op='new',seed=859,teams=4,games=(17,12),role='P'))
    state=b.state
    opening=b.view()['team_competition']
    club=opening['club']
    assert opening['played']==0 and not opening['recent'] and opening['rank'] is None
    upcoming=opening['next_game']
    matching=next(pair for pair in schedule(LeagueConfig(4,opening['remaining']))[0] if club in pair)
    assert upcoming['opponent'] in matching and upcoming['home']==(club==matching[1])

    week=advance_days(state,7,True)
    assert week==advance_days(advance_days(state,3,True),4,True)
    real_recorder=integrated.season_steps

    def omit_game_evidence(*args,**kwargs):
        return real_recorder(*args,**dict(kwargs,record_games=False))

    with patch('integrated.season_steps',omit_game_evidence):
        baseline=advance_days(state,7,True)
    assert without_team_games(week)==baseline
    b.state=week
    saved=json.dumps(week,sort_keys=True)
    live_players=current_players(week)
    for side in ('B','P'):
        for tier in ('first','farm'):
            player=next(p for p in live_players if p['role']==side and p['league']==tier and p['club']==club)
            card=summary(week,player,live_players)
            table=b.world_read(dict(kind='summary',tier=tier))['standings']['rows']
            assert card['standing']==next(r for r in table if r['club']==club)
            recent=card['recent']
            assert [g['day'] for g in recent]==[7,6,5,4,3]
            match_count=week['games'][tier=='farm']
            rounds=schedule(LeagueConfig(4,match_count))
            assert card['remaining']==match_count-7 and card['next_game']['day']==8
            for event in recent:
                away,home=next(pair for pair in rounds[event['day']-1] if club in pair)
                assert event['opponent']==(away if club==home else home)
                assert event['home']==(club==home)
                if event['outcome'] in ('win','loss','tie'):
                    x,y=event['scored'],event['allowed']
                    assert event['outcome']==('win' if x>y else 'loss' if x<y else 'tie')
            rank_rows=card['club_rankings']
            ratio=next(row for row in rank_rows if row['metric']==('AVG' if side=='B' else 'ERA'))
            assert ratio['required']==(22 if side=='B' else 21)
            if ratio['workload']<ratio['required']:assert ratio['rank'] is None
            if tier=='first':
                for race in card['title_races']:
                    rankings=b.world_read(dict(kind='leaders',metric=race['metric'],tier=tier))['rows']
                    entry=next(r for r in rankings if r['id']==player['id'])
                    assert (race['rank'],race['value'])==(entry['rank'],entry['value'])
                    detail=b.world_read(dict(kind='player',metric=race['metric'],tier=tier,id=player['id']))
                    assert detail['trend']==[dict(year=2027,value=entry['value'],qualified=True,final=False)]
            for unavailable in ('retired','unsigned'):
                assert summary(week,dict(player,league=unavailable),live_players) is None
    assert json.dumps(week,sort_keys=True)==saved

    clone=Bridge()
    clone.restore({'auto':json.dumps(week)},present=False)
    assert clone.view()['team_competition']==b.view()['team_competition']
    legacy=Bridge()
    legacy.restore({'auto':json.dumps(baseline)},present=False)
    assert not legacy.view()['team_competition']['recent']
    assert legacy.view()['team_competition']['next_game']==clone.view()['team_competition']['next_game']

    b.state=advance_days(week,5,True)
    farm_players=current_players(b.state)
    head=next(p for p in farm_players if p['league']=='farm')
    farm_final=summary(b.state,head,farm_players)
    assert farm_final['remaining']==0 and farm_final['next_game'] is None
    assert farm_final['table_status']=='final' and farm_final['recent'][0]['day']==12

    b.state=advance_days(b.state,5,True)
    final=b.state['offseason']
    assert final['result']['team_games']['first'][-1][0]==17
    assert final['result']['team_games']['farm'][-1][0]==12
    assert b.world_read(dict(kind='summary'))['titles']==final['market_awards']['titles']
    for metric in ('AVG','OBP','HR','RBI','H','SB','ERA','W','SV','K','HP'):
        rank_rows=b.world_read(dict(kind='leaders',metric=metric,tier='first'))['rows']
        award=final['market_awards']['titles'].get(metric)
        if award:
            assert {r['id'] for r in rank_rows if r['rank']==1}==set(award['ids'])
            assert rank_rows[0]['value']==award['value']

    tie_fixture=deepcopy(week)
    stand=tie_fixture['partial']['league_states']['first']['teams']
    for row in stand:
        row.update(W=3,L=3,T=1)
    tied=summary(tie_fixture,next(p for p in live_players if p['league']=='first'),live_players)
    assert tied['rank']==1 and tied['tied_first']


with redirect_stdout(StringIO()):
    run()
print('Team competition: real next/recent games, save parity, qualification, ties, and 11 final title metrics passed')
