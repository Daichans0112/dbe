"""Audit naturally generated entrants under the default product rules (L3)."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from itertools import chain
import json
import os
from pathlib import Path
from statistics import median
from subprocess import check_output
from unittest.mock import patch

from awakening import awaken, candidates
from browser_bridge import Bridge, current_players
from career_exposure_audit import evidence
from simulation_lab import advance_season


def audit_world(seed, years, teams, games, role):
    bridge = Bridge()
    careers = {}
    exposures = set()

    def observe(player, year, age, peak, *, world_seed=None):
        row = careers.get(player.id)
        def observe_candidates(ability, current_age, current_peak):
            options = candidates(ability, current_age, current_peak)
            if row is not None and options:
                exposures.add(player.id)
            return options

        with patch('awakening.candidates', observe_candidates):
            result = awaken(player, year, age, peak, world_seed=world_seed)
        if row is not None and result:
            row['awakening_age'] = age
        return result

    def action(command):
        # Offseason choices are previewed by running speculative development.
        # Observe the committed transaction only.
        if command['op'] == 'finish':
            with patch('awakening.awaken', side_effect=observe):
                bridge.step(command)
        else:
            bridge.step(command)

    with open(os.devnull, 'w') as sink, redirect_stdout(sink):
        bridge.step(dict(op='new', seed=seed, teams=teams, games=games, role=role))
        first = bridge.state['next_year']
        for year in range(first, first + years):
            for player in current_players(bridge.state):
                ability = player['ability']
                profile = ability['profile']
                pid = player['id']
                documented = profile.get('entry_route', '不明') != '不明'
                debut = profile.get('entry_year', first if documented and year == first else None)
                if pid not in careers and documented and debut == year:
                    careers[pid] = dict(seed=seed, id=pid, role=player['role'], debut=debut,
                        entry_age=ability['age'], traits=dict(ability['traits']),
                        focus=pid == bridge.state['focus'], seasons=0, unsigned_seasons=0,
                        eligible_seasons=0, exit_year=None, awakening_age=None, outcomes={})
                row = careers.get(pid)
                if row is not None and row['exit_year'] is None:
                    row['seasons'] += 1
                    row['unsigned_seasons'] += player['league'] == 'unsigned'
            exposures.clear()
            advance_season(bridge, action)
            for player in current_players(bridge.state):
                row = careers.get(player['id'])
                if row is None or row['exit_year'] is not None:
                    continue
                row['eligible_seasons'] += player['id'] in exposures
                row['awakening_count'] = len(player['ability'].get('secret_awakenings', ()))
                for label in sorted(evidence(player['ability'])):
                    row['outcomes'].setdefault(label, year)
                if player['league'] == 'retired':
                    row['exit_year'] = year
    return list(careers.values())


def describe(rows):
    ages = [row['awakening_age'] for row in rows if row['awakening_age'] is not None]
    counts = Counter(label for row in rows for label in row['outcomes'])
    normal = {'awakening:skill_breakthrough', 'awakening:potential_breakthrough'}
    ordinary = sum(bool(normal.intersection(row['outcomes'])) for row in rows)
    legendary = sum(any(label.startswith('legendary:') for label in row['outcomes']) for row in rows)
    return dict(entrants=len(rows), awakened=len(ages), unawakened=len(rows)-len(ages),
                ordinary_awakening=ordinary, special_awakening=sum(
                    any(label.startswith('awakening:') and label not in normal for label in row['outcomes'])
                    for row in rows),
                legendary_technique=legendary, ever_eligible=sum(row['eligible_seasons'] > 0 for row in rows),
                median_seasons=median(row['seasons'] for row in rows) if rows else None,
                median_eligible_seasons=median(row['eligible_seasons'] for row in rows) if rows else None,
                median_first_age=median(ages) if ages else None, first_ages=dict(sorted(Counter(ages).items())),
                awakening_counts=dict(Counter(row['awakening_count'] for row in rows)),
                outcomes=dict(sorted(counts.items())))


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        for group in ('all', f"role:{row['role']}", f"seed:{row['seed']}",
                      'focus' if row['focus'] else 'npc', f"debut:{row['debut']}",
                      'traits:all_normal' if all(v == 'normal' for v in row['traits'].values())
                      else 'traits:at_least_one_special',
                      *(f'{key}:{value}' for key, value in row['traits'].items())):
            groups[group].append(row)
    return {name: dict(all=describe(cohort),
                       retired=describe([row for row in cohort if row['exit_year'] is not None]),
                       ongoing=describe([row for row in cohort if row['exit_year'] is None]))
            for name, cohort in sorted(groups.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', required=True, type=int, nargs='+')
    parser.add_argument('--years', type=int, default=15)
    parser.add_argument('--teams', type=int, default=12)
    parser.add_argument('--games', type=int, nargs=2, default=(143, 120))
    parser.add_argument('--role', default='B', choices=('B', 'P'))
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or min(args.years, args.workers) < 1:
        parser.error('unique seeds, positive years and positive workers required')
    root = Path(__file__).resolve().parents[1]
    manifest = root / 'manifest.json'
    revision = (json.loads(manifest.read_text())['revision'] if manifest.is_file()
                else check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip())
    inputs = [(seed, args.years, args.teams, args.games, args.role) for seed in args.seeds]
    with ProcessPoolExecutor(max_workers=min(args.workers, len(inputs))) as pool:
        rows = list(chain.from_iterable(pool.map(audit_world, *zip(*inputs))))
    assert len(rows) == len({(row['seed'], row['id']) for row in rows})
    assert all(row['awakening_count'] == sum(k.startswith('awakening:') for k in row['outcomes'])
               == int(row['awakening_age'] is not None) for row in rows)
    result = dict(revision=revision,
                  seeds=args.seeds, years=args.years, teams=args.teams, games=args.games, focus_role=args.role,
                  decision='decline optional events; automatic market; default balanced training',
                  summary=summarize(rows), careers=rows)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
