"""Opening career, safe project lock and immutable goal completion."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json

from browser_bridge import Bridge, current_players
from career_info import update_goal
from daily_checkpoint import advance_days
from player_store import Player


def focus(b):
    return next(row for row in current_players(b.state) if row['id']==b.state['focus'])


with redirect_stdout(StringIO()):
    for role in ('B','P'):
        b=Bridge()
        preview=b.draft_preview(859,role,1)[0]
        assert b.state is None
        b.step(dict(op='new',seed=859,role=role,update6_model=1,economy_policy=3,candidate=preview['id']))
        row=focus(b)
        assert row['ability']['skill']==preview['skill']
        assert b.state['partial']['day']==0
        assert all(not p['records'] and p['fatigue']==0 and p['injured_until']==0
                   and not p['ability'].get('registration') for p in current_players(b.state))
        ready=json.dumps(b.state)
        restored=Bridge();restored.restore({'auto':ready},present=False)
        assert advance_days(restored.state,7,True)==advance_days(advance_days(b.state,1,True),6,True)
        b.step(dict(op='season_training',plan='balanced'))
        row=focus(b)
        plan='contact' if role=='B' else 'control'
        row['ability']['event_training']=dict(plan=plan,until=14)
        same=deepcopy(b.state)
        b.step(dict(op='season_training',plan=plan))
        assert b.state==same
        try:b.step(dict(op='season_training',plan='balanced'))
        except ValueError:pass
        else:raise AssertionError('replaced a running project')
        b.step(dict(op='rest',days=3))
        assert focus(b)['ability']['event_training']['until']==14
        b.step(dict(op='cancel_project'))
        assert not focus(b)['ability'].get('event_training')
        assert b.state['season_training']['plan']=='balanced'
        goal=deepcopy(b.state['career_goal'])
        row=focus(b);row['records']['2027:farm']={'G':1}
        update_goal(b.state,Player(**row));update_goal(b.state,Player(**row))
        assert b.state['career_goal']['id']==goal['id'] and b.state['career_goal']['completed']
        assert not any(e['event']=='goal_completed' for e in b.state['events'])
        b.step(dict(op='ack_goal'))
        assert sum(e['event']=='goal_completed' for e in b.state['events'])==1
        assert not b.state.get('career_goal',{}).get('completed')
print('Day zero, draft parity, project lock, rest, replay and single goal completion passed')
