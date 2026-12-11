"""Compare actual career decisions under legacy, G, and depth workloads."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
from statistics import mean

from browser_bridge import Bridge, current_players
from contract_market import can_continue
from simulation_lab import advance_season


def run(task):
    seed, role, policy, workload, years = task
    b = Bridge()
    axis = 0 if role == 'B' else 2
    plan = 'contact' if role == 'B' else 'control'
    depth = policy in ('depth','experience')
    rows = []
    with open(os.devnull, 'w') as sink, redirect_stdout(sink):
        b.step(dict(op='new', seed=seed, role=role, update6_model=int(policy != 'legacy'),
                    match_model=2, development_depth=int(depth), experience_focus=int(policy=='experience'), economy_policy=3, valuation_policy=1))
        pid = b.state['focus']

        def focus():
            return next(p for p in current_players(b.state) if p['id'] == pid)

        initial = focus()['ability']['skill'][:]
        timing = focus()['ability']['traits']['timing']
        for _ in range(years):
            p = focus()
            year = b.state['next_year']
            if p['league'] in ('farm', 'first'):
                b.step(dict(op='season_training', plan=plan))
            elif p['league'] == 'unsigned' and depth:
                b.step(dict(op='independent_plan', plan=plan))
            if depth and p['league'] != 'retired':
                b.step(dict(op='practice_intensity', level=workload))
            opening = p['ability']['skill'][:]
            event_offset = len(b.state['events'])
            season_end = {}

            def observe(s):
                player = focus()
                season_end['skill'] = player['ability']['skill'][:]
                season_end['fatigue'] = player['fatigue']
                season_end['injury_until'] = player['injured_until']
                season_end['league'] = player['league']
                if player['league'] in ('farm', 'first'):
                    b.step(dict(op='training', plan=plan))

            def decide(command):
                if command['op']=='market_decision':
                    market=b.state['offseason']['market']
                    if can_continue(b.state,market) and not market['options']:
                        command=dict(op='market_decision',decision='continue')
                b.step(command)

            advance_season(b, decide, observe_market=observe)
            p = focus()
            active = [q for q in current_players(b.state) if q['league'] in ('first', 'farm')]
            cohorts = {}
            for q in active:
                a = q['ability']
                cohorts.setdefault((a['traits']['timing'], a['age']), []).append(mean(a['skill']))
            h = b.state['history'][-1]
            rows.append(dict(year=year, age=p['ability']['age'], league=p['league'], opening=opening,
                closing=p['ability']['skill'][:], season_end=season_end,
                first=p['records'].get(f'{year}:first', {}), farm=p['records'].get(f'{year}:farm', {}),
                mean_active=mean(mean(q['ability']['skill']) for q in active),
                cohorts=[dict(timing=t, age=a, values=values) for (t,a),values in sorted(cohorts.items())],
                first_league=h['leagues']['first'],
                first_war=h['awards']['war'].get(str(pid), 0),
                events=[e['event'] for e in b.state['events'][event_offset:]
                        if e.get('id') == pid and e['event'] in
                        ('release','market_continue','market_return','no_offer_retire','voluntary_retire')],
                practice=p['ability'].get('career_observations', {}).get(str(year), {}).get('practice', {})))
    return dict(seed=seed, role=role, policy=policy, workload=workload or None,
                initial=initial, axis=axis, timing=timing, seasons=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--years', type=int, default=3)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--experience-pair',action='store_true',help='compare matched normal practice with and without experience')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.experience_pair:
        cohorts=((875,'B'),(876,'P'))
        configs=[('depth','normal'),('experience','normal')]
    else:
        cohorts=((873,'B'),(874,'P'))
        configs=[('legacy',''),('g',''),*(('depth',name) for name in ('light','normal','high','limit'))]
    tasks=[(seed,role,policy,level,args.years)
           for seed,role in cohorts for policy,level in configs]
    with ProcessPoolExecutor(args.workers) as workers:
        rows = list(workers.map(run, tasks))
    width=len(configs)
    for offset in range(0,len(rows),width):
        assert all(row['initial']==rows[offset]['initial'] for row in rows[offset:offset+width])
    args.output.write_text(json.dumps(rows, ensure_ascii=False, separators=(',',':'))+'\n')
