"""Compare existing and revised contract rules with matched starting worlds."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from random import Random
from world_random import stream_seed
from statistics import mean, quantiles

from awards import evaluate
from career import evolve
from integrated import run
from player_store import Player, Store


def simulate(seed, teams, games, years, policy, rng_version):
    world_seed = seed if rng_version == 3 else None
    rng = Random(stream_seed(seed,'career-offseason') if rng_version == 3 else seed + 999)
    store = None
    initial = {}
    outcomes = {}
    ages, skills, rookies = [], [], []
    decisions = Counter()
    for index in range(years):
        year = 2027 + index
        with redirect_stdout(StringIO()):
            season = run(seed+index,teams,games,store,year,index*365,world_seed=world_seed)
        store = Store(Player(**p) for p in season['players'])
        if index == 0:
            initial = {p.id:p.ability['traits']['timing'] for p in store.players.values()
                       if p.ability['profile']['entry_route'] != '不明'}
        awards = evaluate(list(store.players.values()),year,games[0],
                          season['standings'],season['field_runs'])
        events = evolve(store,rng,year,awards['war'],seed=seed,
                        season_days=max(games),retirement_policy=policy,world_seed=world_seed)
        decisions.update(e['event'] for e in events)
        for p in store.players.values():
            if p.id in initial and p.league == 'retired':
                outcomes.setdefault(p.id,index+1)
        roster=Counter((p.club,p.league,p.role) for p in store.players.values() if p.league!='retired')
        assert len(roster)==teams*4 and set(roster.values())=={13}
        active=[p for p in store.players.values() if p.league!='retired']
        ages.extend(p.ability['age'] for p in active)
        skills.extend(mean(p.ability['skill']) for p in active)
        rookies.append(sum(e['event']=='rookie' for e in events))
    early=sum(outcomes.get(pid, years+1)<=3 for pid in initial)
    late={pid for pid,timing in initial.items() if timing in ('late','ultra_late')}
    late_early=sum(outcomes.get(pid, years+1)<=3 for pid in late)
    return dict(early_retired=early,rookie_cohort=len(initial),late_early_retired=late_early,
                late_cohort=len(late),contract_cuts=decisions['release'],
                no_offer_retired=decisions['no_offer_retire'],voluntary_retired=decisions['voluntary_retire'],
                replacements=sum(rookies),roster_team_seasons=teams*years,
                age_mean=round(mean(ages),3),skill_mean=round(mean(skills),3),
                skill_deciles=[round(x,2) for x in quantiles(skills,n=10)][::4])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds',nargs='+',type=int,default=[42,101])
    parser.add_argument('--teams',type=int,default=12)
    parser.add_argument('--games',nargs=2,type=int,default=(143,120))
    parser.add_argument('--years',type=int,default=4)
    parser.add_argument('--rng-version',type=int,choices=(2,3),default=3)
    args=parser.parse_args()
    if args.years<3:
        parser.error('at least 3 years are needed for early-retirement follow-up')
    for seed in args.seeds:
        for policy in (1,2):
            summary=simulate(seed,args.teams,tuple(args.games),args.years,policy,args.rng_version)
            print(json.dumps(dict(seed=seed,policy=policy,rng_version=args.rng_version,teams=args.teams,
                                  games=args.games,years=args.years,**summary)),flush=True)


if __name__=='__main__':
    main()
