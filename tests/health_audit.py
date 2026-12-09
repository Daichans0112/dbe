"""Measure observed injuries per appearance and calendar days lost."""
import argparse
from collections import Counter, defaultdict
import contextlib
import io
import json
from random import Random
from statistics import mean, quantiles
from unittest.mock import patch

from awards import evaluate
from career import evolve
from health import fatigue_score
from integrated import run
from player_store import Player, Store


def audit(seeds, years):
    games = (143, 120)
    metrics = defaultdict(Counter)
    fatigue = defaultdict(list)
    injury_days = defaultdict(list)
    scheduled_player_days = Counter()
    original_record = Store.record

    def record(store, pid, league, day, year, stats, load, deadline):
        player = store.players[pid]
        cohort = 'batter' if player.role == 'B' else 'starter' if stats.get('GS') else 'reliever'
        metrics[cohort]['appearances'] += stats['G']
        fatigue[cohort].append(fatigue_score(player.role, load))
        if deadline > day + 1:
            metrics[cohort]['injuries'] += 1
            days = max(0, min(deadline, (year - 2027) * 365 + max(games)) - day - 1)
            metrics[cohort]['calendar_days_lost_in_season'] += days
            injury_days[cohort].append(deadline-day-1)
        original_record(store, pid, league, day, year, stats, load, deadline)

    for seed in seeds:
        store = None
        rng = Random(seed + 999)
        for index in range(years):
            year = 2027 + index
            with patch.object(Store, 'record', record), contextlib.redirect_stdout(io.StringIO()):
                result = run(seed + index, 12, games, store, year, 365 * index)
            store = Store(Player(**p) for p in result['players'])
            for player in store.players.values():
                if player.league != 'retired':
                    scheduled_player_days[player.role] += max(games)
            awards = evaluate(list(store.players.values()), year, games[0],
                              result['standings'], result['field_runs'])
            evolve(store, rng, year, awards['war'])
            print(f'completed seed={seed} year={year}', flush=True)

    for label, row in sorted(metrics.items()):
        row['injury_pct_per_appearance'] = round(100 * row['injuries'] / row['appearances'], 3)
        row['fatigue_mean'] = round(mean(fatigue[label]), 2)
        row['fatigue_p95'] = quantiles(fatigue[label], n=100, method='inclusive')[94]
        row['absence_mean_days'] = round(mean(injury_days[label]), 2) if injury_days[label] else 0
    availability = {}
    for role, cohorts in [('B', ('batter',)), ('P', ('starter', 'reliever'))]:
        lost = sum(metrics[label]['calendar_days_lost_in_season'] for label in cohorts)
        availability[role] = round(100 * (1 - lost / scheduled_player_days[role]), 3)
    print(json.dumps(dict(seeds=seeds, seasons_per_seed=years,
                          health_availability_pct=availability, cohorts=metrics), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', nargs='+', type=int, default=[42, 101])
    parser.add_argument('--years', type=int, default=2)
    opts = parser.parse_args()
    audit(opts.seeds, opts.years)
