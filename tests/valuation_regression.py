"""Candidate WAR conservation and pricing/settlement boundaries."""
import json
from unittest.mock import patch

from awards import evaluate
from browser_bridge import Bridge, current_players
from contract_market import stage
from economy_policy3 import packages
from player_store import Player
from valuation import quote_annual


def run():
    cards=[Player(i,'P',{},0,'first',records={'2027:first':row})
           for i,row in enumerate((dict(G=25,GS=25,O=450,R=60),
                                   dict(G=50,GS=0,O=150,R=14),
                                   dict(G=15,O=90,R=22)),1)]
    standings=[dict(W=70,L=73,T=0)]
    legacy=evaluate(cards,2027,143,standings)['war']
    role=evaluate(cards,2027,143,standings,valuation_policy=1)['war']
    assert legacy[1]<role[1] and legacy[2]>role[2]
    assert abs(sum(legacy.values())-sum(role.values()))<1e-10
    assert evaluate(cards,2027,143,standings)['war']==legacy
    assert quote_annual(0,True,1)==16 and quote_annual(0,False,1)==5
    assert quote_annual(12,True,1)>quote_annual(6,True,1)
    assert quote_annual(0,True,.5) < 16
    assert packages([(2,0,0)],5,False,annual_pricing=lambda v,h:quote_annual(v,True,h))==[]

    b=Bridge()
    b.step(dict(op='new',seed=509,teams=2,games=(36,30),economy_policy=3,valuation_policy=2))
    snapshot={'auto':json.dumps(b.state)}
    c=Bridge()
    c.restore(snapshot,present=False)
    b.step(dict(op='advance',days=30))
    for _ in range(30):
        c.step(dict(op='advance',days=1))
    assert b.state==c.state

    state=b.state
    players=[Player(**p) for p in current_players(state)]
    p=next(p for p in players if p.league=='first')
    p.ability['skill']=[85.]*3
    with patch('career.exit_probabilities',return_value=(0,0)):
        baseline=stage(dict(state,valuation_policy=1),players,{'war':{}})
        option=stage(state,players,{'war':{}})
    key=str(p.id)
    assert option['rights'][key]==baseline['rights'][key]=='reserve'
    assert option['terms'][key]['salary']>baseline['terms'][key]['salary']
    assert min(c['salary'] for c in option['terms'].values())>=5
    print('Role WAR conservation, candidate prices, rights and restored split replay passed')


if __name__=='__main__':
    run()
