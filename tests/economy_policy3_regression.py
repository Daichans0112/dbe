"""Institutional economy prototype: observable service, pricing and obligations."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from random import Random
from statistics import mean
from time import perf_counter
from unittest.mock import patch

from browser_bridge import Bridge,current_players
from contract_market_regression import checkpoint
from contracts import contract, initialize, room
from daily_checkpoint import advance_days
from economy_policy3 import eligibility, projected, renewal_floor, salary, packages
from market_clearing import adjusted
from player_store import Player
from roster import make


def run():
    state=checkpoint()
    state['economy_policy']=3
    roster=[Player(**p) for p in current_players(state)]
    state['economy']=initialize(state,roster)
    with patch('career.exit_probabilities',return_value=(0,0)):
        whole=advance_days(state,36,True)
        split=state
        for _ in range(5):split=advance_days(json.loads(json.dumps(split)),7,True)
    assert whole==split and state['economy']['registration']=={}
    board=whole['offseason']['market']
    assert len(board['economy']['registration'])>0
    assert max(board['economy']['registration'].values())<=145
    b=Bridge()
    view=b.restore({'auto':json.dumps(whole)})
    clone=Bridge()
    assert clone.restore(b.slots)==view
    for controller in (b,clone):
        if controller.view()['contracts']['pending']:
            controller.act(dict(op='market_decision',decision='auto'))
        while controller.view()['choices']:
            choice=controller.view()['choices'][0]
            controller.act(dict(op='choose',key=choice['key'],decision='decline'))
        controller.act(dict(op='finish'))
    assert b.slots==clone.slots
    assert min(room(b.state['economy'],2028).values())>=0
    p=roster[0]
    p.ability['profile']['entry_route']='大卒'
    ledger={'registration':{str(p.id):145*7}}
    assert eligibility(ledger,p)==(True,False)
    p.ability['profile']['entry_route']='高卒'
    assert eligibility(ledger,p)==(False,False)
    ledger['registration'][str(p.id)]=145*9
    assert eligibility(ledger,p)==(True,True)
    offer=dict(club=0,packages=[(200,2),(260,1)])
    assert adjusted(offer,{(0,2028):255,(0,2029):0},2028)['salary']==260
    assert adjusted(offer,{(0,2028):5,(0,2029):0},2028) is None
    guaranteed=contract(state['focus'],roster[0].club,2027,90,7,'reserve')
    state['economy']['active'][str(state['focus'])]=guaranteed
    with patch('career.exit_probabilities',side_effect=lambda player,*args,**kw:
               (int(player.id==state['focus']),0)):
        retiring=advance_days(state,36,True)
    assert guaranteed in retiring['offseason']['market']['economy']['dead']
    assert str(state['focus']) not in retiring['offseason']['market']['economy']['active']
    locked=Bridge()
    locked.restore({'auto':json.dumps(retiring)})
    locked.act(dict(op='market_decision',decision='auto'))
    locked.act(dict(op='finish'))
    assert guaranteed in locked.state['economy']['dead']
    assert renewal_floor(100)==75 and renewal_floor(200)==120
    assert salary(30)>salary(15)>salary(5)
    assert len(packages([(12,1,0)]*7,5,False))==7
    fresh=Bridge()
    fresh.step(dict(op='new',seed=509,teams=2,games=(36,30),economy_policy=3))
    assert fresh.state['market_evidence']==1
    p=Player(1,'B',dict(age=26,skill=[70.]*3),0,'first')
    key=(2027,p.id)
    regular={'G':100,'OUT':300,'1B':90,'HR':10}
    cameo={'G':100,'OUT':75,'1B':22,'HR':3}
    def forecast(row, workload):
        p.records={'2027:first':row}
        return projected(p,2027,143,{key:2},100,509,0,1,1,workload_evidence=workload)[0]
    assert forecast(regular,False)==forecast(cameo,False)
    assert forecast(cameo,True)>forecast(regular,True)
    assert forecast({'G':1,'HR':1},True)<forecast(cameo,True)
    assert 'market_exit' not in next(row['ability'] for row in locked.state['players']
                                     if row['id']==state['focus'])
    state['market_evidence']=1
    with patch('career.exit_probabilities',side_effect=lambda player,*args,**kw:
               (int(player.id==state['focus']),0)):
        retiring=advance_days(state,36,True)
    revised=Bridge()
    revised.restore({'auto':json.dumps(retiring)})
    revised.act(dict(op='market_decision',decision='auto'))
    revised.act(dict(op='finish'))
    assert guaranteed in revised.state['economy']['dead']
    assert next(row['ability']['market_exit'] for row in revised.state['players']
                if row['id']==state['focus'])==dict(year=2027,outcome='voluntary_retire',willingness='retire')
    print('Policy 3 registration, split replay, seven-year ladder, budget and price floor passed')


def sample(trials):
    labels={'small':(25,60,1,4),'regular':(27,72,112,4),'rookie':(19,92,0,0),
            'late':(29,69,20,1),'old':(40,72,112,4),'star':(25,100,130,22),
            'negative':(30,40,100,-3),'durable':(35,81,100,4),'injured':(29,81,70,4),
            'breakout':(25,93,24,2)}
    totals={label:Counter() for label in labels}
    started=perf_counter()
    for i in range(trials):
        for label,(age,skill,games,war) in labels.items():
            a=make(Random(i),i+1,'C')
            a.update(age=age,skill=[skill]*3,ability_history=[[2026,60]] if label=='breakout' else [])
            p=Player(i+1,'B',a,0,'first',injured_until=520 if label=='injured' else 0,
                     records={'2027:first':{'G':games}})
            estimates=[projected(p,2027,143,{(2027,p.id):war},65,509,0,h,1.) for h in (1,5)]
            rate,value,health,_=estimates[0]
            totals[label].update(rate=rate,war=value,health=health,salary=salary(value) if health else 0,
                                 year5=estimates[1][1])
    return dict(trials_per_case=trials,seconds=perf_counter()-started,cases={
        label:{k:v/trials for k,v in values.items()} for label,values in totals.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--trials',type=int)
    args=parser.parse_args()
    if args.trials:
        print(json.dumps(sample(args.trials),indent=2))
    else:
        with redirect_stdout(io.StringIO()) as log:
            run()
        print(log.getvalue().splitlines()[-1])
