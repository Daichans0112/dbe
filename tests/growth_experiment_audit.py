"""Matched world experiments. All seasons use the production match and market loop."""
import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import redirect_stdout
from time import perf_counter
from pathlib import Path
from statistics import mean

from browser_bridge import Bridge, current_players
from simulation_lab import advance_season


def audit(case, years, teams, games):
    seed,model=case
    b=Bridge()
    started_at=perf_counter()
    comparable={}
    annual=[]
    with open(os.devnull,'w') as sink,redirect_stdout(sink):
        b.step(dict(op='new',seed=seed,role='P' if seed%2==0 else 'B',teams=teams,games=games,growth_experiment=model))
        for _ in range(years):
            year=b.state['next_year']
            started=current_players(b.state)
            active=[p for p in started if p['league'] in ('first','farm')]
            old={p['id']:p['ability']['skill'][:] for p in active}
            farm_ids={p['id'] for p in active if p['league']=='farm'}
            for p in active:
                a=p['ability']
                if a['profile'].get('entry_route','不明')!='不明' and p['id'] not in comparable:
                    comparable[p['id']]=dict(role=p['role'],entry_year=year,initial=mean(a['skill']),peak=mean(a['skill']),
                                             axis_peak=a['skill'][0],games=0,war=0.,retired=False,
                                             entry_age=a['age'],entry_axes=a['skill'][:],entry_ceiling=mean(a['talent']),
                                             talent=a['traits']['potential'],seasons=[])
            observed={}
            def observe(state):
                result=state['offseason']['result']
                observed['promotions']={event['up'] for event in result['events'] if 'up' in event}
                observed['players']={p['id']:p for p in result['players'] if p['id'] in old}
            event_start=advance_season(b,b.step,observe_market=observe)
            events={}
            for event in b.state['events'][event_start:]:
                if event['event'] in ('release','no_offer_retire','voluntary_retire','contract_signed',
                                      'contract_renewed','contract_fa','contract_requested','market_continue'):
                    events.setdefault(event['id'],[]).append(event['event'])
            contracts=b.state['economy']['active']
            players=current_players(b.state)
            season=b.state['history'][-1]
            played=[p for p in players if p['id'] in old]
            gains=[value-v for p in played for value,v in zip(p['ability']['skill'],old[p['id']])]
            war=season['awards']['war']
            for p in played:
                if row:=comparable.get(p['id']):
                    skills=p['ability']['skill']
                    row['peak']=max(row['peak'],mean(skills))
                    row['axis_peak']=max(row['axis_peak'],skills[0])
                    row['war']+=war.get(str(p['id']),0.)
                    row['games']+=p['records'].get(f'{year}:first',{}).get('G',0)
                    row['retired']=p['league']=='retired'
                    before=observed['players'][p['id']]
                    pre=before['ability']
                    farm=before['records'].get(f'{year}:farm',{})
                    first=before['records'].get(f'{year}:first',{})
                    entry_axis=max(range(3),key=row['entry_axes'].__getitem__)
                    contract=contracts.get(str(p['id']))
                    row['seasons'].append(dict(year=year,age=pre['age'],status=p['league'],
                        first_games=first.get('G',0),first_outs=first.get('O',0),
                        farm_games=farm.get('G',0),farm_outs=farm.get('O',0),
                        promoted=p['id'] in observed['promotions'],
                        growth=mean(skills)-mean(old[p['id']]),specialty=old[p['id']][entry_axis],
                        specialization=max(old[p['id']])-mean(old[p['id']]),
                        premarket_gap=mean(max(0,limit-skill) for skill,limit in zip(pre['skill'],pre['talent'])),
                        war=war.get(str(p['id']),0.),next_salary=contract['salary'] if contract else None,
                        events=events.get(p['id'],[])))
            after=[p for p in players if p['league'] in ('first','farm')]
            annual.append(dict(year=year,league=season['leagues']['first'],skill_mean=mean(mean(p['ability']['skill']) for p in after),
                               active=len(after),ss=sum(max(p['ability']['skill'])>100 for p in after),
                               promotions=sum(p['id'] in farm_ids for p in after if p['league']=='first'),
                               retired=sum(p['league']=='retired' for p in played),gain10=sum(g>=10 for g in gains),gain_axes=len(gains),
                               discoveries=[row['discovery']['after']-row['discovery']['before'] for p in played
                                    if (row:=p['ability'].get('growth_last',{})).get('year')==year and row['discovery']]))
    # Same start-year observation window for mobility (late entrants are censored).
    original={pid:p for pid,p in comparable.items() if p['entry_year']==2027}
    count=len(original)//4
    bottom=set(sorted(original,key=lambda pid:(original[pid]['initial'],pid))[:count])
    def top(key):return set(sorted(original,key=lambda pid:(original[pid][key],pid))[-count:]) if count else set()
    return dict(seed=seed,experiment=model,annual=annual,initial_n=len(original),
                total_mobility=len(bottom & top('peak')),axis_mobility=len(bottom & top('axis_peak')),
                bottom_n=count,played_first=sum(p['games']>0 for p in original.values()),cumulative_war=sum(p['war'] for p in original.values()),
                seconds=perf_counter()-started_at,careers=comparable)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases',nargs='+',default=['509:0','509:1','509:2','509:4','509:7','510:0','510:7'])
    parser.add_argument('--years',type=int,default=5)
    parser.add_argument('--teams',type=int,default=12)
    parser.add_argument('--games',nargs=2,type=int,default=(143,120))
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    cases=[tuple(map(int,key.split(':'))) for key in args.cases]
    with ProcessPoolExecutor(args.workers) as pool:
        jobs={pool.submit(audit,case,args.years,args.teams,tuple(args.games)):case for case in cases}
        results={}
        for job in as_completed(jobs):
            results[jobs[job]]=job.result()
            print(f'completed {jobs[job]}',flush=True)
        result=[results[case] for case in cases]
    args.output.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
