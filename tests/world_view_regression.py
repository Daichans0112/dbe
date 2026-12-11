"""WORLD pages, earned runs, real standings, archive and chart integrity."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json

from browser_bridge import Bridge,current_players
from growth_chart import chart
from daily_checkpoint import advance_days
from player_store import Player
from simulation_lab import advance_season


def run():
    b=Bridge()
    b.step(dict(op='new',seed=859,teams=4,games=(54,44),role='P'))
    pid=b.state['focus']
    state=json.dumps(b.state,sort_keys=True)
    first=b.world_read(dict(kind='summary'))
    assert first['standings']['status']=='unavailable' and first['day']==0
    roster=b.world_read(dict(kind='roster',tier='farm',limit=5))
    rest=b.world_read(dict(kind='roster',tier='farm',limit=5,start=5))
    assert roster['total']==104 and rest['total']==104
    assert {p['id'] for p in roster['rows']}.isdisjoint(p['id'] for p in rest['rows'])
    detail=b.world_read(dict(kind='player',id=pid))
    assert not {'talent','peak','growth_g','latent'} & detail['player']['ability'].keys()
    assert json.dumps(b.state,sort_keys=True)==state
    b.step(dict(op='advance',days=7))
    for tier in ('first','farm'):
        latest=b.world_read(dict(kind='summary',tier=tier))
        assert latest['revision']>first['revision'] and latest['standings']['status']=='current'
        standings=latest['standings']['rows']
        assert sum(r['W'] for r in standings)==sum(r['L'] for r in standings)
        assert all(r['W']+r['L']+r['T']==7 for r in standings)
    ended_farm=Bridge();ended_farm.state=advance_days(b.state,37,True)
    assert ended_farm.world_read(dict(kind='summary',tier='farm'))['standings']['status']=='final'
    outcomes=b.world_read(dict(kind='leaders',metric='ERA',qualified=False))
    assert outcomes['rows']
    with_era=next(p for p in current_players(b.state) if p['id']==outcomes['rows'][0]['id'])
    log=with_era['records']['2027:first']
    assert 27*log['ER']/log['O']==outcomes['rows'][0]['value']
    own=next(p for p in current_players(b.state) if p['id']==pid)
    assert not chart(Player(**own),2027,'development',7)['forecast']
    for _ in range(3):advance_season(b,b.step)
    for tier in ('first','farm'):
        historic=b.world_read(dict(kind='summary',tier=tier,year=2027))
        assert historic['standings']['status']=='final'
        assert all(row['remaining']==0 for row in historic['standings']['rows'])
    all_history=b.world_read(dict(kind='archive',year=2027,limit=5))
    assert all_history['total']>len(all_history['rows'])==5
    assert b.world_read(dict(kind='market'))['rows']
    results=b.world_read(dict(kind='player',id=pid,year=2027))
    assert all(key.startswith('2027:') for key in results['player']['records'])
    clone=Bridge()
    clone.restore({'auto':json.dumps(b.state)},present=False)
    assert clone.state==b.state

    ability=dict(age=24,skill=[65,61,58],talent=[99]*3,peak=28,
                 career_growth_history={str(y):dict(age=20+i,axes=[58+i,55+i,53+i])
                                        for i,y in enumerate((2027,2028,2029))})
    fake=Player(1,'B',ability,0,'farm')
    evidence=chart(fake,2030,'development',0)
    assert len(evidence['forecast'])==2
    assert evidence==chart(Player(1,'B',dict(ability,talent=[5]*3,peak=82),0,'farm'),2030,'development',0)
    without=deepcopy(fake);without.ability['career_growth_history'].pop('2028')
    assert not chart(without,2030,'development',0)['forecast']
    fake.league='retired'
    assert not chart(fake,2030,'retired',0)['forecast']


with redirect_stdout(StringIO()):
    run()
print('Bounded WORLD routes, actual first/farm standings, ERA, revisions and hidden-free trend passed')
