"""Summarize comparable year-end checkpoints without touching the engine state."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from statistics import mean, median

from contracts import payroll, room
from economy_policy3 import eligibility
from player_store import Player


def describe(values):
    values=sorted(values)
    return dict(n=len(values),mean=round(mean(values),2),median=median(values),
                p90=values[(9*len(values)-1)//10],p99=values[(99*len(values)-1)//100],max=values[-1])


def summary(path):
    state=json.loads(path.read_text())
    year=state['next_year']
    ledger=state['economy']
    players={p['id']:p for p in state['players']}
    active=ledger['active']
    terms=Counter(c['end']-c['start']+1 for c in active.values())
    registered=[p for p in players.values() if p['league']!='retired']
    last_war=state['history'][-1]['awards']['war']
    groups={}
    for key,term in active.items():
        p=players[int(key)]
        a=p['ability']['age']
        war=last_war.get(key,0)
        for group in (p['role'],term['rights'],
                      'U24' if a<24 else '24-29' if a<30 else '30-35' if a<36 else '36+',
                      'WAR>=2' if war>=2 else 'WAR<0' if war<0 else 'WAR[0,2)'):
            groups.setdefault(group,[]).append(term['salary'])
    committed,_=payroll(ledger,year)
    market=Counter(e['event'] for e in state['events']
                   if e.get('event','').startswith('contract_') or e.get('event') in
                   ('transfer','release','no_offer_retire','voluntary_retire'))
    leaders=Counter(max(range(len(h['standings'])),key=lambda c:
                        h['standings'][c]['W']/max(1,h['standings'][c]['W']+h['standings'][c]['L']))
                    for h in state['history'])
    domestic,overseas=(None,None)
    if state['economy_policy']==3:
        rights=[eligibility(ledger,Player(**p)) for p in registered]
        domestic=sum(d for d,_ in rights)
        overseas=sum(o for _,o in rights)
    top=max(active.values(),key=lambda c:c['salary'])
    focus=players[state['focus']]
    return dict(seed=state['seed'],policy=state['economy_policy'],seasons=len(state['history']),
                salaries=describe([c['salary'] for c in active.values()]),terms=terms,
                contract_total=describe([c['salary']*(c['end']-c['start']+1) for c in active.values()]),
                disaggregated={k:describe(v) for k,v in groups.items()},
                payroll=[dict(club=i,committed=committed[i,year],cap=club['cap'])
                         for i,club in enumerate(ledger['clubs'])],
                minimum_room=min(room(ledger,year).values()),
                future_obligations=sum(v for (_,y),v in committed.items() if y>year),
                total_players=len(players),active=len(registered),
                age_groups=Counter('U24' if p['ability']['age']<24 else '24-29' if p['ability']['age']<30
                                   else '30-35' if p['ability']['age']<36 else '36+' for p in registered),
                domestic=domestic,overseas=overseas,market=market,leaders=leaders,
                highest=dict(term=top,age=players[top['player']]['ability']['age'],
                             last_war=last_war.get(str(top['player']),0)),
                focus=dict(id=focus['id'],league=focus['league'],salary=active.get(str(focus['id'])),
                           earnings=ledger.get('earnings',{})))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('checkpoints',type=Path,nargs='+')
    args=p.parse_args()
    print(json.dumps([summary(path) for path in args.checkpoints],ensure_ascii=False,indent=2))
