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


def interval_bucket(gap, season_day):
    if gap > season_day:
        return 'season debuts'
    if gap == 1:
        return '1 day'
    if gap <= 3:
        return '2–3 days'
    if gap <= 5:
        return '4–5 days'
    return '6+ days'


def summarize(row, loads, absences):
    row['injuries'] += 0
    row['injury_pct_per_appearance'] = round(100 * row['injuries'] / row['appearances'], 3)
    row['fatigue_mean'] = round(mean(loads), 2)
    row['fatigue_p95'] = quantiles(loads, n=100, method='inclusive')[94] if len(loads) > 1 else loads[0]
    row['absence_mean_days'] = round(mean(absences), 2) if absences else 0
    return row


def audit(seeds, years):
    games = (143, 120)
    metrics = defaultdict(Counter)
    fatigue = defaultdict(list)
    injury_days = defaultdict(list)
    scheduled_player_days = Counter()
    original_record = Store.record
    streaks = {}
    workloads = defaultdict(lambda: (Counter(), [], []))

    def record(store, pid, league, day, year, stats, load, deadline):
        player = store.players[pid]
        cohort = 'batter' if player.role == 'B' else 'starter' if stats.get('GS') else 'reliever'
        metrics[cohort]['appearances'] += stats['G']
        score = fatigue_score(player.role, load)
        fatigue[cohort].append(score)
        injury = deadline > day
        if player.role == 'P':
            gap = day - player.last_played
            season_day = day - (year - 2027) * 365
            streak = streaks.get(pid, 1) + 1 if gap == 1 and season_day > 0 else 1
            streaks[pid] = streak
            streak_label = f'{streak} days' if streak < 4 else '4+ days'
            for label in (('interval', interval_bucket(gap, season_day)), ('streak', streak_label)):
                row, loads, absences = workloads[(cohort, *label)]
                row['appearances'] += stats['G']
                row['injuries'] += injury
                loads.append(score)
                if injury:
                    absences.append(deadline - day - 1)
        if injury:
            metrics[cohort]['injuries'] += 1
            days = max(0, min(deadline, (year - 2027) * 365 + max(games)) - day - 1)
            metrics[cohort]['calendar_days_lost_in_season'] += days
            injury_days[cohort].append(deadline-day-1)
        original_record(store, pid, league, day, year, stats, load, deadline)

    for seed in seeds:
        store = None
        streaks.clear()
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
        summarize(row, fatigue[label], injury_days[label])
    workload_metrics = {
        '/'.join(key): summarize(*row) for key, row in sorted(workloads.items())
    }
    availability = {}
    for role, cohorts in [('B', ('batter',)), ('P', ('starter', 'reliever'))]:
        lost = sum(metrics[label]['calendar_days_lost_in_season'] for label in cohorts)
        availability[role] = round(100 * (1 - lost / scheduled_player_days[role]), 3)
    print(json.dumps(dict(seeds=seeds, seasons_per_seed=years,
                          health_availability_pct=availability, cohorts=metrics,
                          pitcher_workload=workload_metrics), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', nargs='+', type=int, default=[42, 101])
    parser.add_argument('--years', type=int, default=2)
    opts = parser.parse_args()
    audit(opts.seeds, opts.years)
