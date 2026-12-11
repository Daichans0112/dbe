"""Model G boundaries, unsigned choices and first-day auto interruption."""
from contextlib import redirect_stdout
import io
import json
from random import Random
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from career_reentry_regression import restore, player
from independent import practice, settle
from match_model import exceptional_talent, transform
from player_store import Player
from roster import make
from traits import initialize_traits


def run():
    for weight in (.2,.4,.45):
        x=transform(100,weight)
        h=.0001
        assert abs((x-transform(100-h,weight))/h-(transform(100+h,weight)-x)/h)<1e-6
        assert transform(115,weight)>x
    rng=Random(11)
    shapes=[sum(v>50 for v in exceptional_talent([50]*3,rng)) for _ in range(10000)]
    assert .18<shapes.count(3)/len(shapes)<.22
    assert set(shapes)=={1,3}
    b=Bridge()
    b.step(dict(op='new',seed=509,teams=2,games=(36,30),match_model=2))
    c=restore(b)
    with patch('browser_bridge.trigger_day',return_value=500):
        b.step(dict(op='advance',days=7))
        for _ in range(7): c.step(dict(op='advance',days=1))
    assert b.state==c.state and b.state['match_model']==2
    assert all(p['ability']['match_model']==2 for p in current_players(b.state))

    ability=make(Random(3),10,'1B')
    initialize_traits(ability,Random(4))
    ability.update(age=39,peak=28)
    p=Player(10,'B',ability,0,'unsigned',injured_until=20)
    practice(p,'rehab',0,509)
    assert p.injured_until==19
    practice(p,'maintain',7,509)
    assert p.ability['independent_progress']['maintain']==0
    practice(p,'maintain',21,509)
    with patch('technology.research') as study:
        practice(p,'research',28,509)
        study.assert_called_once_with(p,28,509,independent=True)
    report=settle(p,2027,36)
    assert report['sessions']==dict(maintain=1,research=1,rehab=1)
    assert 'independent_progress' not in p.ability and min(report['after'])<min(report['before'])

    def swap(first,farm,day):
        if day==14:
            j=next((j for j,p in enumerate(farm) if p.id==focus),None)
            if j is not None:return (0,j)
        if day==28:
            i=next((i for i,p in enumerate(first) if p.id==focus),None)
            if i is not None:return (i,0)
        return None
    a=Bridge()
    a.step(dict(op='new',seed=509,teams=2,games=(36,36),economy_policy=2))
    a.step(dict(op='ack_notices',ids=[n['id'] for n in a.state['notifications']]))
    focus=a.state['focus']
    assert player(a)['league']=='farm'
    manual=restore(a)
    full=restore(a)
    with patch('integrated.choose_batter_swap',side_effect=swap), \
         patch('match.injury_probability',return_value=0), \
         patch('browser_bridge.trigger_day',return_value=500):
        view=a.act(dict(op='auto_progress',years=1))
        for _ in range(14):manual.step(dict(op='advance',days=1))
        full.step(dict(op='advance',days=30))
    assert view['auto_progress']['reason']=='roster'
    assert a.state['partial']['day']==15 and player(a)['league']=='first'
    assert a.state==manual.state and restore(a).state==a.state
    assert player(full)['league']=='farm'
    assert json.loads(a.slots['auto'])==a.state


if __name__=='__main__':
    with redirect_stdout(io.StringIO()):
        run()
    print('Model G, unsigned choices, transient roster stop and exact replay passed')
