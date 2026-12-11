"""L1/L2 sampled production functions and L3 transport-free world replay."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import csv
from itertools import repeat
import hashlib
import json
import os
import subprocess
from pathlib import Path
from random import Random
from statistics import mean
import sys
from time import perf_counter
from zipfile import ZipFile, ZIP_DEFLATED


def output(rows, path):
    if path is None:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif path.suffix == '.csv':
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows({k: json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v
                              for k,v in row.items()} for row in rows)
    else:
        path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')


def sample(args):
    from career import exit_probabilities
    from checkpoint import new
    from contract_market import stage
    from contracts import economic_value, forecast, initialize
    from daily_checkpoint import advance_days
    from health import injury_deadline, injury_probability, recovery_rate
    from latent import attributes
    from player_store import Player
    from roster import make
    from technology import research
    from traits import develop, initialize_traits

    rng = Random(args.seed)
    totals = Counter()
    categories = Counter()
    started = perf_counter()
    if args.probe == 'market':
        with open(os.devnull,'w') as sink, redirect_stdout(sink):
            world = advance_days(new(args.seed,args.teams,tuple(args.games)),1,True)
        players = [Player(**p) for p in world['partial']['players']]
        world['economy_policy']=args.economy_policy
        world['economy']=initialize(world,players)
        for player in players[:args.fa_players]:
            if args.economy_policy==3:
                world['economy']['registration'][str(player.id)]=145*8
            else:
                world['economy']['service'][str(player.id)]=6
        if args.cap is not None:
            for club in world['economy']['clubs']:
                club['cap']=args.cap
        for index in range(args.trials):
            world['seed'] = args.seed + index
            plan = stage(world,players,{'war':{}})
            categories.update(plan['rights'].values())
            totals.update(signed=len(plan['signed']),competing=plan['multiple_candidates'])
    else:
        for index in range(args.trials):
            ability = make(rng,index+1,args.position)
            ability['age'] = args.age
            initialize_traits(ability,rng)
            if args.skills:
                ability['skill'] = list(args.skills)
            ability['profile'] = {'birth_year':2027-args.age,'entry_route':'検証','entry_year':2027}
            ability['world_seed'] = args.seed
            player = Player(index+1,args.role,ability,0,'first',records={
                '2027:first':{'G':args.appearances,'O':args.outs}})
            if args.probe == 'recruit':
                totals.update(skill=mean(ability['skill']),talent=mean(ability['talent']),peak=ability['peak'])
                totals.update(attributes(ability))
                categories[ability['traits']['potential']]+=1
            elif args.probe == 'growth':
                prior=mean(ability['skill'])
                for year in range(2027,2027+args.years):
                    events=develop(player,rng,year,world_seed=args.seed)
                    categories.update(e['event'] for e in events)
                    if args.technique:
                        for week in range(0,args.games[0],7):
                            t=research(player,(year-2027)*365+week,args.seed)
                            if t:
                                categories['legendary_technology' if t.get('legendary') else 'technology']+=1
                totals.update(skill_delta=mean(ability['skill'])-prior)
            elif args.probe == 'health':
                chance=injury_probability(args.role,args.fatigue,ability['dur'])
                totals.update(probability=chance,recovery=recovery_rate(args.role,ability['dur'],ability['recovery']))
                if rng.random()<chance:
                    categories['sampled_injury']+=1
                    totals.update(absence=injury_deadline(0,args.role,args.fatigue,ability['recovery'],args.severity))
            elif args.probe == 'retention':
                voluntary,cut=exit_probabilities(player,2027,{player.id:args.war},retirement_policy=2,season_days=args.games[0])
                totals.update(voluntary_probability=voluntary,release_probability=cut)
            elif args.probe == 'valuation':
                value,available,uncertainty=forecast(player,2027,args.games[0],{(2027,player.id):args.war},
                    args.scouting,args.seed,0,args.years,available=args.availability)
                totals.update(expected_war=value,availability=available,uncertainty=uncertainty,
                              unconstrained_offer=economic_value(value) if available>0 else 0)
    seconds=perf_counter()-started
    return [dict(probe=args.probe,trials=args.trials,seconds=seconds,trials_per_second=args.trials/seconds,
                 means={k:v/args.trials for k,v in totals.items()},counts=dict(categories))]


def advance_season(bridge, action, decision='decline', observe_market=None):
    """Drive the actual career decisions to one committed year boundary."""
    from offseason import market_pending, pending
    while not bridge.state.get('offseason'):
        offer=bridge.state.get('season_offer')
        command=dict(op='choose',key=offer['key'],decision=decision) if offer else dict(op='advance',days=200)
        action(command)
    if observe_market is not None:
        observe_market(bridge.state)
    if market_pending(bridge.state):
        action(dict(op='market_decision',decision='auto'))
    while choices:=pending(bridge.state,bridge.state['focus']):
        action(dict(op='choose',key=choices[0]['key'],decision=decision))
    start=len(bridge.state['events'])
    action(dict(op='finish'))
    return start


def run_world(seed,args):
    from browser_bridge import Bridge, current_players
    from checkpoint import save

    bridge=Bridge()
    started=perf_counter()
    progress=[]
    with open(os.devnull,'w') as sink, redirect_stdout(sink):
        if args.resume:
            raw=args.resume.read_text()
            obj=json.loads(raw)
            bridge.restore(obj['slots'] if 'slots' in obj else {'auto':raw},present=False)
            seed=bridge.state['seed']
        else:
            bridge.step(dict(op='new',seed=seed,role=args.role,teams=args.teams,games=args.games,
                             economy_policy=args.economy_policy,foundation_policy=args.foundation_policy,valuation_policy=args.valuation_policy,match_model=args.match_model,
                             pitch_experiment=args.pitch_experiment))
        if args.inject:
            injection=json.loads(args.inject.read_text())
            player=next(p for p in current_players(bridge.state) if p['id']==injection['id'])
            player['ability'].update(injection.get('ability',{}))
            if 'records' in injection:
                player['records'].update(injection['records'])
        if args.years<len(bridge.state['history']):
            raise ValueError('target year precedes checkpoint')
        while len(bridge.state['history'])<args.years:
            tick=perf_counter()
            market_stats={}
            def observe(candidate):
                staged=candidate['offseason'].get('market')
                if staged is None:return
                rights=staged['rights']
                fa={key for key,status in rights.items() if status=='fa'}
                market_stats.update(fa_entrants=len(fa),
                    fa_assigned=len(fa & staged['signed'].keys()),
                    competing_all_rights=staged.get('multiple_candidates'),
                    exiting_without_reserved_slot=len(staged['openings'].keys()-staged['signed'].keys()))
            event_start=advance_season(bridge,bridge.step,args.decision,
                                       observe if 'market' in args.stats else None)
            state=bridge.state
            roster=current_players(state)
            record=dict(seed=seed,year=state['next_year']-1,seconds=perf_counter()-tick)
            if 'roster' in args.stats:
                record['active']=sum(p['league'] in ('first','farm') for p in roster)
                record['retired']=sum(p['league']=='retired' for p in roster)
                record['unsigned']=sum(p['league']=='unsigned' for p in roster)
                record['focus_league']=next(p['league'] for p in roster if p['id']==state['focus'])
            if 'valuation' in args.stats and 'economy' in state:
                from phasec_audit import describe
                contracts=state['economy']['active']
                record['valuation']=dict(
                    salaries=describe([c['salary'] for c in contracts.values()]),
                    first_team=describe([contracts[str(p['id'])]['salary'] for p in roster if p['league']=='first']),
                    farm=describe([contracts[str(p['id'])]['salary'] for p in roster if p['league']=='farm']),
                    active_terms=dict(Counter(c['end']-c['start']+1 for c in contracts.values())))
            if 'match' in args.stats:
                from awards import batting
                annual=state['history'][-1]
                hitters=[p['records'][f"{annual['year']}:first"] for p in roster
                         if p['role']=='B' and f"{annual['year']}:first" in p['records']]
                total=Counter()
                for row in hitters:
                    total.update(row)
                _,_,pa=batting(total)
                leaders=annual['awards']['titles']
                record['match']=dict(annual['leagues']['first'],pa=pa,
                    rates={k:total[k]/max(1,pa) for k in ('BB','K','HR')},
                    leaders={k:leaders[k]['value'] for k in ('AVG','HR','ERA') if k in leaders},
                    qualified_400=sum(h>=.4*ab for h,ab,exposure in map(batting,hitters)
                                      if 10*exposure>=31*state['games'][0] and ab),
                    hitters_60hr=sum(row.get('HR',0)>=60 for row in hitters))
            if 'ratings' in args.stats:
                from technology import effective
                active=[p for p in roster if p['league'] in ('first','farm')]
                record['ratings']=dict(
                    raw_over_100=[p['id'] for p in active if max(p['ability']['skill'])>100],
                    effective_over_100=[p['id'] for p in active if max(effective(p['ability']))>100],
                    talent_over_100=[p['id'] for p in active if max(p['ability']['talent'])>100])
            if 'events' in args.stats:
                record['events']=dict(Counter(e['event'] for e in state['events'][event_start:] if 'event' in e))
            if 'market' in args.stats:record['market']=market_stats
            progress.append(record)
            at=len(state['history'])
            if args.checkpoints and (at==args.years or args.checkpoint_every and at%args.checkpoint_every==0):
                save(state,args.checkpoints/f'seed-{seed}-season-{at}.json')
    return progress or [dict(seed=seed,year=bridge.state['next_year']-1,seconds=perf_counter()-started)]


def world(args):
    if args.resume and len(args.seeds)!=1:
        raise ValueError('resume accepts a single checkpoint')
    if len(set(args.seeds))!=len(args.seeds):
        raise ValueError('duplicate seed')
    if args.workers>1 and len(args.seeds)>1:
        with ProcessPoolExecutor(max_workers=min(args.workers,len(args.seeds))) as executor:
            batches=list(executor.map(run_world,args.seeds,repeat(args)))
    else:
        batches=[run_world(seed,args) for seed in args.seeds]
    return [row for batch in batches for row in batch]


def package(path):
    repo=Path(__file__).resolve().parents[1]
    raw=(repo/'engine_bundle.json').read_bytes()
    source=json.loads(raw)
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
    with ZipFile(path,'w',ZIP_DEFLATED) as bundle:
        bundle.writestr('manifest.json',json.dumps(dict(revision=revision,
            engine_bundle_sha256=hashlib.sha256(raw).hexdigest(),python='3.12'),indent=2)+'\n')
        bundle.writestr('README.md',(repo/'docs/PERFORMANCE_LAB.md').read_text())
        for name,module in sorted(source.items()):
            bundle.writestr('engine/'+name,module)
        for name in ('tests/simulation_lab.py','tests/performance_profile.py','tests/headless_replay_regression.py',
                     'tests/contract_market_regression.py','tests/market_choices_regression.py','tests/economy_policy3_regression.py',
                     'tests/phasec_audit.py','docs/PERFORMANCE_LAB.md','docs/NPB_ECONOMY_EVIDENCE.md',
                     'docs/audits/performance-phase-b.json',
                     'docs/audits/performance-foundation.json','docs/audits/performance-sample.json',
                     'docs/audits/update6-foundation.json','docs/UPDATE6_FOUNDATION_AUDIT.md',
                     'tests/foundation_distribution_audit.py','tests/foundation_regression.py',
                     'tests/market_attribution.py','tests/training_returns_audit.py',
                     'tests/exceptional_career_audit.py','docs/audits/update6-market-workload.json',
                     'tests/fa_market_trace.py','tests/run_environment_audit.py',
                     'tests/valuation_regression.py','docs/UPDATE6_VALUATION_CANDIDATES.md',
                     'tests/model_g_product_regression.py','tests/model_g_calibration.py','tests/career_g_lifecycle_audit.py','tests/product_career_flow_regression.py','tests/archive_progress_benchmark.py',
                     'docs/UPDATE6_MODEL_G_PACKAGE.md','docs/audits/update6-model-g-package.json',
                     'docs/UPDATE6_PRODUCT_PROGRESS.md','docs/audits/product-career-archive-performance.json',
                     'tests/career_exposure_audit.py','tests/career_lifetime_audit.py',
                     'docs/UPDATE6_RESEARCH_INTEGRATION.md','docs/audits/update6-career-lifetime.json.gz',
                     'tests/career_turning_points_audit.py','tests/career_turning_points_regression.py',
                     'docs/UPDATE6_CAREER_TURNING_POINTS.md','docs/audits/update6-career-turning-points.json',
                     'docs/audits/update6-valuation-candidates.json',
                     'docs/audits/update6-fa-trace.json','docs/audits/npb-2025-run-environment.json',
                     'docs/UPDATE6_MARKET_WORKLOAD.md'):
            bundle.write(repo/name,name)
        if (repo/'docs/audits/economy-phase-c.json').is_file():
            bundle.write(repo/'docs/audits/economy-phase-c.json','docs/audits/economy-phase-c.json')
        bundle.writestr('requirements.txt','numpy\nscipy\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='mode',required=True)
    probe=sub.add_parser('sample')
    probe.add_argument('probe',choices=('recruit','growth','health','retention','valuation','market'))
    probe.add_argument('--trials',type=int,default=10000)
    probe.add_argument('--seed',type=int,default=509)
    probe.add_argument('--role',choices=('B','P'),default='B')
    probe.add_argument('--position',default='C')
    probe.add_argument('--age',type=int,default=22)
    probe.add_argument('--skills',type=float,nargs=3)
    probe.add_argument('--years',type=int,default=1)
    probe.add_argument('--technique',action='store_true')
    probe.add_argument('--fatigue',type=float,default=70)
    probe.add_argument('--severity',type=float,default=.5)
    probe.add_argument('--war',type=float,default=0)
    probe.add_argument('--appearances',type=int,default=30)
    probe.add_argument('--outs',type=int,default=90)
    probe.add_argument('--scouting',type=int,default=65)
    probe.add_argument('--availability',type=float,default=1)
    probe.add_argument('--teams',type=int,default=2)
    probe.add_argument('--games',type=int,nargs=2,default=[36,30])
    probe.add_argument('--economy-policy',type=int,choices=(2,3),default=2)
    probe.add_argument('--fa-players',type=int,default=0)
    probe.add_argument('--cap',type=int)
    probe.add_argument('--output',type=Path)
    simulation=sub.add_parser('world')
    simulation.add_argument('--seeds',type=int,nargs='+',default=[509])
    simulation.add_argument('--teams',type=int,default=12)
    simulation.add_argument('--games',type=int,nargs=2,default=[143,120])
    simulation.add_argument('--years',type=int,default=10)
    simulation.add_argument('--role',choices=('B','P'),default='P')
    simulation.add_argument('--economy-policy',type=int,choices=(0,1,2,3),default=2)
    simulation.add_argument('--valuation-policy',type=int,choices=(0,1,2),default=0)
    simulation.add_argument('--match-model',type=int,choices=(0,1,2),default=0)
    simulation.add_argument('--pitch-experiment',type=int,choices=(0,1),default=0)
    simulation.add_argument('--foundation-policy',type=int,choices=(0,1),default=1)
    simulation.add_argument('--decision',choices=('accept','decline'),default='decline')
    simulation.add_argument('--workers',type=int,default=1)
    simulation.add_argument('--checkpoints',type=Path)
    simulation.add_argument('--checkpoint-every',type=int,default=0)
    simulation.add_argument('--stats',choices=('roster','events','market','ratings','valuation','match'),nargs='*',default=['roster','events'])
    simulation.add_argument('--resume',type=Path)
    simulation.add_argument('--inject',type=Path)
    simulation.add_argument('--output',type=Path)
    pack=sub.add_parser('package')
    pack.add_argument('archive',type=Path)
    args=parser.parse_args()
    if args.mode=='package':
        package(args.archive)
    else:
        if (args.years<1 or args.teams<2 or min(args.games)<1
                or getattr(args,'trials',1)<1 or getattr(args,'workers',1)<1
                or getattr(args,'checkpoint_every',0)<0 or not 0<=getattr(args,'availability',1)<=1 or getattr(args,'fa_players',0)<0):
            parser.error('positive trials, years, games and workers, and at least two clubs are required')
        output((sample if args.mode=='sample' else world)(args),args.output)

if __name__=='__main__':
    main()
