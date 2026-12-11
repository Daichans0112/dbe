"""Matched standard careers with real daily and offseason focus decisions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
from statistics import mean

from browser_bridge import Bridge, current_players
from simulation_lab import advance_season


def run(task):
    seed,role,policy,years=task
    b=Bridge()
    plan='contact' if role=='B' else 'control'
    axis=0 if role=='B' else 2
    annual=[]
    with open(os.devnull,'w') as sink,redirect_stdout(sink):
        b.step(dict(op='new',seed=seed,role=role,update6_model=policy,match_model=2,
                    economy_policy=3,valuation_policy=1))
        pid=b.state['focus']
        entrants={p['id']:dict(skill=p['ability']['skill'],age=p['ability']['age'],role=p['role'])
                  for p in current_players(b.state)
                  if p['ability']['profile'].get('entry_route','不明')!='不明'}
        for _ in range(years):
            year=b.state['next_year']
            focus=next(p for p in current_players(b.state) if p['id']==pid)
            if focus['league'] in ('farm','first'):
                b.step(dict(op='season_training',plan=plan))
            market={}
            def stage(s):
                for p in current_players(s):
                    if p['league'] not in ('farm','first'):
                        continue
                    a=p['ability']
                    pending=a['age']<25 and a['age']<a['peak'] and mean(a['talent'])>=65 and mean(a['talent'])-mean(a['skill'])>=10
                    market[p['id']]=(a['age'],pending)
                ready=next(p for p in current_players(s) if p['id']==pid)
                if ready['league'] in ('farm','first'):
                    b.step(dict(op='training',plan=plan))
            advance_season(b,b.step,observe_market=stage)
            focus=next(p for p in current_players(b.state) if p['id']==pid)
            active=[p for p in current_players(b.state) if p['league'] in ('first','farm')]
            exits=set(market)-{p['id'] for p in active}
            h=b.state['history'][-1]
            a=focus['ability']
            observed=a.get('career_observations',{}).get(str(year),{})
            performance=focus['records'].get(f'{year}:first',{})
            farm=focus['records'].get(f'{year}:farm',{})
            stats=dict(games=performance.get('G',0),starts=performance.get('GS',0),
                       outs=performance.get('O',0),farm_games=farm.get('G',0),farm_outs=farm.get('O',0),
                       war=h['awards']['war'].get(str(pid),0.))
            career=observed
            annual.append(dict(year=year, age=a['age'],league=focus['league'],skill=a['skill'],
                target=a['skill'][axis],stats=stats,practice=career.get('practice',{}),
                offseason=career.get('offseason'),league_results=h['leagues']['first'],
                titles=h['awards']['titles'],active=len(active),entries=len({p['id'] for p in active}-set(market)),
                mean_age=mean(p['ability']['age'] for p in active), age50=sum(p['ability']['age']>=50 for p in active),
                promising=sum(is_promising for _,is_promising in market.values()),
                promising_exits=sum(market[i][1] for i in exits),exits=len(exits),
                contract=b.state['economy']['active'].get(str(pid)),
                npc_entrants_active=sum(p['id']!=pid and p['id'] in entrants for p in active)))
        exhibits=b.archive()
    return dict(seed=seed,role=role,policy=policy,focus=pid,entrants=entrants,
                seasons=annual,archive_moments=len(exhibits[0]['moments']) if exhibits else 0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--years',type=int,default=6)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    tasks=[(seed,role,policy,args.years) for seed,role in ((857,'B'),(858,'P')) for policy in (0,1)]
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(run,tasks))
    for baseline,candidate in zip(rows[::2],rows[1::2]):
        assert baseline['entrants']==candidate['entrants'] and baseline['focus']==candidate['focus']
    args.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
