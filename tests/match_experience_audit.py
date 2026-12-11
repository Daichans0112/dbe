"""Read-only U8/U9 experience allocation probes on official game records.

Runs the actual league and contract loop. The alternative scores express a
fraction of an existing practice budget, with neither added ability nor RNG.
Possible consequences to playing time, games and careers require a later
causal intervention. This audit measures exposure and allocated opportunities.
"""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import json
import math
import os
from pathlib import Path
from statistics import mean
import subprocess

from browser_bridge import Bridge, current_players
from player_store import ROSTER_LEAGUES
from simulation_lab import advance_season


# SF is distinct from OUT in this engine. IBB is already included in BB.
PA = ('1B', '2B', '3B', 'HR', 'K', 'OUT', 'DP', 'ROE', 'BB', 'SF')


def exposures(score):
    return sum(score.get(key, 0) for key in PA)


def candidate_scores(role, major, farm, season_games):
    first, second = exposures(major), exposures(farm)
    workload = first + second
    games = major.get('G', 0) + farm.get('G', 0)
    starts = major.get('GS', 0) + farm.get('GS', 0)
    reference = 450 if role == 'B' else 250 + 450 * starts / max(1, games)
    reference *= season_games / 143
    return dict(
        first_only=min(1., math.sqrt(first / reference)),
        combined=min(1., math.sqrt(workload / reference)),
        first_premium=min(1., math.sqrt((1.25*first + .75*second) / reference)),
    )


def details(seed, years, teams, games):
    role = 'B' if seed % 2 else 'P'
    bridge = Bridge()
    data, seasons = [], []
    with open(os.devnull, 'w') as sink, redirect_stdout(sink):
        bridge.step(dict(op='new', seed=seed, role=role, teams=teams, games=games, economy_policy=3))
        for _ in range(years):
            year = bridge.state['next_year']
            roster = [p for p in current_players(bridge.state) if p['league'] in ROSTER_LEAGUES]
            ranked = defaultdict(list)
            for p in roster:
                ranked[p['role']].append((mean(p['ability']['skill']), p['id']))
            low_quartile = {pid for pool in ranked.values() for _, pid in sorted(pool)[:len(pool)//4]}
            event_start = len(bridge.state['events'])
            advance_season(bridge, bridge.step)
            players = {p['id']:p for p in current_players(bridge.state)}
            league = bridge.state['history'][-1]['leagues']['first']
            events = Counter(e['event'] for e in bridge.state['events'][event_start:])
            seasons.append(dict(year=year, first_record=league, career_events=dict(events),
                                active_after=sum(p['league'] in ROSTER_LEAGUES for p in players.values())))
            for entry in roster:
                pid = entry['id']
                player = players[pid]
                score = player['records'].get(f'{year}:first', {})
                farm = player['records'].get(f'{year}:farm', {})
                age = entry['ability']['age']
                label = '18–22' if age <= 22 else '23–29' if age <= 29 else '30+'
                levels = 'first' if score.get('G') else 'farm_only' if farm.get('G') else 'no_games'
                stats = dict(seed=seed, year=year, role=entry['role'], age=label, exposure=levels,
                             low_quartile=pid in low_quartile, active_after=player['league'] in ROSTER_LEAGUES,
                             major=exposures(score), farm=exposures(farm))
                data.append(dict(stats, **candidate_scores(entry['role'], score, farm, games[0])))
    return data, dict(seed=seed, years=seasons)


def summarize(samples):
    groups = defaultdict(list)
    for sample in samples:
        role, age, exposure = sample['role'], sample['age'], sample['exposure']
        groups[f'{role}/{exposure}'].append(sample)
        groups[f'{role}/age {age}'].append(sample)
        if sample['low_quartile']:
            groups[f'{role}/low quartile'].append(sample)
    rows = {}
    for name, players in groups.items():
        result = dict(player_seasons=len(players), major=mean(s['major'] for s in players),
                      farm=mean(s['farm'] for s in players), active_after=mean(s['active_after'] for s in players))
        for key in ('first_only', 'combined', 'first_premium'):
            scores = sorted(p[key] for p in players)
            result[key] = dict(mean=mean(scores), median=scores[(len(scores)-1)//2],
                               p90=scores[math.ceil(.9*len(scores))-1], capped=scores.count(1.))
        rows[name] = result
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seeds', nargs='+', type=int, default=(1103, 1106, 1117, 1124))
    p.add_argument('--years', type=int, default=2)
    p.add_argument('--teams', type=int, default=12)
    p.add_argument('--games', nargs=2, type=int, default=(143, 120))
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--revision', help='commit of the extracted engine on PYTHONPATH')
    args = p.parse_args()
    if args.years < 1 or args.workers < 1 or len(set(args.seeds)) != len(args.seeds):
        p.error('years/workers must be positive and seeds unique')
    revision = args.revision or subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()
    with ProcessPoolExecutor(args.workers) as executor:
        futures = [executor.submit(details, seed, args.years, args.teams, args.games) for seed in args.seeds]
        results = [future.result() for future in futures]
    samples = [row for rows, _ in results for row in rows]
    out = dict(revision=revision,
               teams=args.teams, games=args.games, world_years=len(args.seeds)*args.years, player_seasons=len(samples),
               model='baseline; alternatives reported read-only and affect no state',
               worlds=[world for _, world in results], by_group=summarize(samples))
    args.output.write_text(json.dumps(out, indent=2, ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
