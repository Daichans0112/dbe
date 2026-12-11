"""Empirical rookie frequencies with an explicit generator, cohort and predicates.

This audit never changes generation or attaches rarity labels to live recruits.
"""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json

from checkpoint import new
from daily_checkpoint import advance_days


from recruit_evidence import PREDICATES


def audit(seeds, teams, games=(143, 120)):
    sample = {'B': [], 'P': []}
    for seed in seeds:
        with redirect_stdout(StringIO()):
            partial = advance_days(new(seed, teams, games), 1, True)['partial']
        for player in partial['players']:
            a = player['ability']
            if a['profile']['entry_route'] != '不明':
                sample[player['role']].append(a)
    assert all(len(rows) == len(seeds) * teams for rows in sample.values())
    results = {}
    for label, (role, predicate) in PREDICATES.items():
        eligible = sample['B']+sample['P'] if role == 'any' else sample[role]
        count = sum(predicate(ability) for ability in eligible)
        results[label] = dict(role=role, count=count, denominator=len(eligible),
                              fraction=count/len(eligible))
    return dict(
        sample='initial_farm_rookies_day_one', teams=teams, seeds=seeds, games=list(games),
        predicates=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed-start', type=int, default=4400)
    parser.add_argument('--worlds', type=int, default=50)
    parser.add_argument('--teams', type=int, default=12)
    parser.add_argument('--games', nargs=2, type=int, default=(143, 120))
    args = parser.parse_args()
    if args.worlds < 1 or args.teams < 2 or args.teams % 2 or min(args.games) < 2:
        parser.error('positive world count, even team count >= 2, and at least 2 game days required')
    seeds = list(range(args.seed_start, args.seed_start+args.worlds))
    print(json.dumps(audit(seeds, args.teams, tuple(args.games)), indent=2))


if __name__ == '__main__':
    main()
