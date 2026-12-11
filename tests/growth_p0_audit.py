"""Compare recruit potential and observed-only training choices using product paths."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from copy import deepcopy
from json import dumps
from math import ceil
import os
from pathlib import Path
from statistics import correlation, mean

from browser_bridge import Bridge, current_players
from checkpoint import new
from contract_market import can_continue
from daily_checkpoint import open_career
from development_depth import CORE, practice
from health import fatigue_score
from player_store import Player
from retirement import development_pressure, observable_exit
from simulation_lab import advance_season

ROLES = ((947, 'B'), (948, 'P'), (953, 'B'), (954, 'P'))


def profile(p):
    a = p['ability']
    return dict(age=a['age'], skill=a['skill'][:], talent=a['talent'][:],
                timing=a['traits']['timing'], learning=a['traits']['learning'],
                peak=a['peak'], efficiency=a.get('growth_g', {}).get('efficiency'))


def quantile(values, fraction):
    return sorted(values)[max(0, ceil(len(values)*fraction)-1)]


def entrants():
    groups = {}
    for seed in range(9510, 9542):
        for g in (0, 1):
            s = open_career(new(seed, foundation_policy=1, update6_model=g))
            for p in current_players(s):
                if p['ability']['profile']['entry_route'] != '不明':
                    groups.setdefault((g, p['role']), []).append(profile(p))
    results = []
    for (g, role), rows in sorted(groups.items()):
        upper = quantile([mean(p['talent']) for p in rows], .75)
        weapon = quantile([max(p['talent']) for p in rows], .75)
        quartile = quantile([mean(p['skill']) for p in rows], .25)
        low = [p for p in rows if mean(p['skill']) <= quartile]
        results.append(dict(g=g, role=role, n=len(rows), low=len(low),
            skill_cut=quartile, talent_q75=upper, weapon_q75=weapon,
            r=correlation([mean(p['skill']) for p in rows],[mean(p['talent']) for p in rows]),
            low_high_mean=sum(mean(p['talent'])>=upper for p in low),
            low_high_weapon=sum(max(p['talent'])>=weapon for p in low),
            low_big_gap=sum(max(y-x for x,y in zip(p['skill'],p['talent']))>=15 for p in low),
            timing=dict(Counter(p['timing'] for p in low))))
    return results


def boundaries():
    b = Bridge()
    b.step(dict(op='new',seed=948,role='P',teams=2,games=(36,30),update6_model=1,development_depth=1))
    p = Player(**next(p for p in current_players(b.state) if p['id']==b.state['focus']))
    risk, workouts = [], []
    for year in range(2027,2033):
        for peak, ceiling in ((24,45),(36,85)):
            q = deepcopy(p)
            q.ability.update(age=22,peak=peak,skill=[30.]*3,talent=[float(ceiling)]*3)
            _, release = observable_exit(q,year,30.,0.,None,143)
            risk.append(dict(year=year,peak=peak,talent=ceiling,release=release,
                             pressure=development_pressure(q.ability['profile'],22,year)))
    assert all(risk[i]['release']==risk[i+1]['release'] for i in range(0,len(risk),2))
    for age in (22,34):
        for room in (0,10):
            q = deepcopy(p)
            q.ability.update(age=age,peak=29,skill=[50.]*3,talent=[50.+room]*3)
            worked = practice(q,2,'normal',0,143)
            workouts.append(dict(age=age,room=room,executed=worked,gain=q.ability['skill'][2]-50,
                maintenance=q.ability['growth_g'].get('maintenance',[0.]*3)[2]))
    return dict(exit=risk,practice=workouts)


def career(task):
    seed, role, strategy, years = task
    b = Bridge()
    options = CORE[role]
    initial_axis = 0 if role == 'B' else 2
    rows = []
    with open(os.devnull,'w') as sink, redirect_stdout(sink):
        draft = b.draft_preview(seed,role,model=1)
        pick = min(draft, key=lambda p: (mean(p['skill']),p['id']))
        b.step(dict(op='new',seed=seed,role=role,candidate=pick['id'],update6_model=1,
                    development_depth=1,economy_policy=3,valuation_policy=1))
        pid = b.state['focus']

        def player():
            return next(p for p in current_players(b.state) if p['id']==pid)

        initial = profile(player())
        assert initial['skill'] == pick['skill']
        axis = initial_axis
        attempted = set()
        for _ in range(years):
            year = b.state['next_year']
            opening = profile(player())
            event_index = len(b.state['events'])
            injuries, switches = set(), []
            market_view = {}
            baseline = opening['skill'][axis]
            interval = 0

            def configure():
                p = player()
                if p['league']=='retired':
                    return
                plan = options[axis]
                op = 'independent_plan' if p['league']=='unsigned' else 'season_training'
                b.step(dict(op=op,plan=plan))
                load = fatigue_score(role,p['fatigue'])
                level = 'light' if strategy=='light' or strategy=='adaptive' and load>=35 else 'normal'
                b.step(dict(op='practice_intensity',level=level))

            configure()

            def act(command):
                nonlocal axis, baseline, interval
                if command['op']=='advance':
                    # Same first decision checkpoints in all conditions.
                    b.step(dict(op='advance',days=30))
                    p = player()
                    if p['injured_until'] > (year-2027)*365:
                        injuries.add(p['injured_until'])
                    if b.state.get('offseason') or b.state.get('season_offer') or p['league']=='retired':
                        return
                    day=b.state['partial']['day']
                    project=p['ability'].get('event_training',{})
                    if strategy=='adaptive' and project.get('until',0) <= (year-2027)*365+day:
                        value=p['ability']['skill'][axis]
                        if day-interval>=28:
                            if value-baseline < .20 and fatigue_score(role,p['fatigue']) < 45 and p['injured_until'] <= (year-2027)*365+day:
                                attempted.add(axis)
                                remaining=[j for j in range(3) if j not in attempted]
                                if remaining:
                                    new_axis=min(remaining, key=p['ability']['skill'].__getitem__)
                                    switches.append(dict(day=day,previous=axis,axis=new_axis,gain=value-baseline))
                                    axis=new_axis
                            baseline=p['ability']['skill'][axis]
                            interval=day
                        configure()
                elif command['op']=='market_decision':
                    market=b.state['offseason']['market']
                    if can_continue(b.state,market) and not market['options']:
                        b.step(dict(op='market_decision',decision='continue'))
                    else:
                        b.step(command)
                else:
                    b.step(command)

            def observe(_state):
                p=player()
                market_view['player']=profile(p)
                market_view['offers']=len(_state['offseason']['market']['options'])
                if p['league'] in ('first','farm'):
                    b.step(dict(op='training',plan=options[axis]))

            advance_season(b, act, observe_market=observe)
            h=b.state['history'][-1]
            p=player()
            rows.append(dict(year=year,opening=opening,market=market_view,closing=profile(p),league=p['league'],
                first=p['records'].get(f'{year}:first',{}).get('G',0),
                farm=p['records'].get(f'{year}:farm',{}).get('G',0),
                war=h['awards']['war'].get(str(pid),0), league_stats=h['leagues']['first'],
                injury_deadlines=sorted(injuries),switches=switches,
                events=[e['event'] for e in b.state['events'][event_index:] if e.get('id')==pid and
                    e['event'] in ('release','market_return','market_continue','no_offer_retire','contract_signed')]))
    return dict(seed=seed,role=role,strategy=strategy,pick=pick,draft=draft,initial=initial,seasons=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--years',type=int,default=3)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--output',type=Path,required=True)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--cohort-only',action='store_true')
    modes.add_argument('--boundaries',action='store_true')
    args=parser.parse_args()
    if args.boundaries:
        result=boundaries()
    elif args.cohort_only:
        result=entrants()
    else:
        tasks=[(seed,role,strategy,args.years) for seed,role in ROLES
               for strategy in ('light','normal','adaptive')]
        with ProcessPoolExecutor(args.workers) as pool:
            result=list(pool.map(career,tasks))
        for i in range(0,len(result),3):
            assert result[i]['initial']==result[i+1]['initial']==result[i+2]['initial']
    args.output.write_text(dumps(result,ensure_ascii=False,indent=2)+'\n')
