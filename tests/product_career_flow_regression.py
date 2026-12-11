"""Product controls, replacement quote boundary and immutable archive replay."""
from contextlib import redirect_stdout
import io
import json
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from contract_market import stage
from daily_checkpoint import advance_days
from market_choices_regression import fixture
from market_model import ProjectedSeason
from player_store import Player


def run():
    b=Bridge()
    b.step(dict(op='new',seed=509,teams=2,games=(36,30)))
    saved=b.state
    stopped=b.act(dict(op='auto_progress',years=3))
    assert stopped['auto_progress']==dict(reason='notice',seasons=0)
    assert b.state==saved
    b.step(dict(op='ack_notices',ids=[r['id'] for r in b.state['notifications']]))
    a=Bridge()
    a.restore({'auto':json.dumps(b.state)},present=False)
    with patch('browser_bridge.trigger_day',return_value=2):
        view=b.act(dict(op='auto_progress',years=3,stop_on_status=False))
        a.step(dict(op='advance',days=200))
    assert view['auto_progress']==dict(reason='season_choice',seasons=0)
    assert a.state==b.state and json.loads(b.slots['auto'])==b.state
    preparation=Bridge()
    preparation.step(dict(op='new',seed=509,teams=2,games=(36,30)))
    preparation.step(dict(op='season_training',plan='contact'))
    focus=preparation.state['focus']
    before=next(p for p in current_players(preparation.state) if p['id']==focus)
    day=preparation.state['partial']['day']
    q=preparation.view()['mentor_options'][0]
    preparation.act(dict(op='mentor',partner=q['id']))
    assert preparation.view()['mentor_selection']['name']==q['name']
    assert preparation.state['season_training']['plan']=='mentor'
    preparation.step(dict(op='rest',days=3))
    after=next(p for p in current_players(preparation.state) if p['id']==focus)
    assert (before['records'],before['fatigue'])==(after['records'],after['fatigue'])
    assert preparation.state['partial']['day']==day
    reload=Bridge()
    reload.restore({'auto':json.dumps(preparation.state)},present=False)
    assert reload.view()['mentor_selection']==preparation.view()['mentor_selection']
    assert reload.view()['condition']['rest_days']==3
    assert reload.view()['mentor_selection']['pause'].startswith('負傷・休養')
    reload.step(dict(op='advance',days=1))
    assert reload.view()['condition']['rest_days']==2
    assert reload.state['season_training']['plan']=='mentor'
    partner=next(row for row in current_players(reload.state) if row['id']==q['id'])
    partner['club']=1-partner['club']
    assert reload.view()['mentor_selection']['name']==q['name']
    assert '選び直し' in reload.view()['mentor_selection']['pause']
    assert reload.state['season_training']['partner']==q['id']
    reload.step(dict(op='season_training',plan='analysis'))
    assert reload.state['season_training']==dict(id=focus,plan='analysis')
    assert reload.view()['mentor_selection'] is None

    market=fixture()
    b.restore({'auto':json.dumps(market)},present=False)
    view=b.act(dict(op='auto_progress',years=3,stop_on_status=False))
    assert view['auto_progress']==dict(reason='market',seasons=0)
    assert b.state==market

    class Fixed:
        def forecast(self, player, **context):
            return ProjectedSeason(2.,1.,1.,0.)

        def terms(self, forecasts, *, level, floor, incumbent):
            return [(max(floor,30),1)]

    p=Bridge()
    p.step(dict(op='new',seed=510,teams=2,games=(36,30),economy_policy=3))
    players=[Player(**row) for row in current_players(p.state)]
    model=Fixed()
    with patch('career.exit_probabilities',return_value=(0,0)):
        result=stage(p.state,players,{'war':{}},model=model)
        assert all(c['salary']>=30 for c in result['terms'].values())
        assert set(result['terms'])==set(result['signed'])
        model.terms=lambda *args,**kw:[(0,8)]
        try:
            stage(p.state,players,{'war':{}},model=model)
        except ValueError as e:
            assert 'invalid contract terms' in str(e)
        else:
            raise AssertionError('invalid custom terms accepted')

    old=dict(p.state,history=[{'fact':{'values':[1,2]}}],events=[{'year':2027,'event':'example'}])
    full=advance_days(old,7,True)
    fast=advance_days(old,7,True,share_archive=True)
    assert fast==full
    assert fast['history'][0] is old['history'][0]
    assert fast['partial'] is not old['partial']
    assert old['events']==[{'year':2027,'event':'example'}]
    assert fast['events'] is not old['events']


if __name__=='__main__':
    with redirect_stdout(io.StringIO()):
        run()
    print('Auto progression stops and replay, swappable quote validation and archive equality passed')
