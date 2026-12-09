"""Real league simulation audit for rarity, including retirement as a competing outcome.

Example: PYTHONPATH=extracted python tests/career_exposure_audit.py --seeds 42 101
"""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import math
import sys

from checkpoint import new
from daily_checkpoint import advance_days
from offseason import finish


THRESHOLDS = (5, 10, 20)


def evidence(ability):
    """Both historical acquisition and retained techniques are observable."""
    outcomes = {f"awakening:{s.get('name', s['kind'])}" for s in ability.get('secret_awakenings', [])}
    for row in ability.get('technology_history', []):
        tech = row['technology']
        if row['event'] in ('invent', 'learn', 'revive') and tech.get('legendary'):
            outcomes.add(f"legendary:{row['event']}:{tech['name']}")
    return outcomes


def audit_world(seed, years, teams, games, role, plan):
    # Same first documented rookie and first day as the career bridge.
    with redirect_stdout(StringIO()):
        state = advance_days(new(seed, teams, games), 1, True)
    rookies = {
        p['id']: dict(
            seed=seed, player_id=p['id'], birth_year=p['ability']['profile'].get('birth_year'), focus=False, role=p['role'], plan='autonomous',
            entry_age=p['ability']['age'], entry_route=p['ability']['profile']['entry_route'],
            entry_potential=p['ability']['traits']['potential'], exit_year=None, outcomes={}, annual=[])
        for p in state['partial']['players']
        if p['ability']['profile']['entry_route'] != '不明'
    }
    focus = next(pid for pid, row in rookies.items() if row['role'] == role)
    state['focus'] = focus
    rookies[focus].update(focus=True, plan=plan)
    if plan != 'balanced':
        state['season_training'] = dict(id=focus, plan=plan)

    for year in range(1, years + 1):
        # Normal engine, fixed training, accept offseason offers by default.
        # No custom retirement logic, guaranteed rewards or manual rest.
        with redirect_stdout(StringIO()):
            state = finish(advance_days(state, max(games), True))
        for player in state['players']:
            row = rookies.get(player['id'])
            if row is None or row['exit_year'] is not None:
                continue
            from awakening import candidates
            a = player['ability']
            row['annual'].append(dict(year=year, age=a['age'], league=player['league'],
                skill_mean=round(sum(a['skill'])/len(a['skill']), 3),
                eligible_next=len(candidates(a, a['age'], a['peak'])) if player['league'] != 'retired' else None))
            if player['league'] == 'retired':
                row['exit_year'] = year
            for label in evidence(player['ability']):
                row['outcomes'].setdefault(label, year)
    return list(rookies.values())


def wilson(count, size):
    # Descriptive only. NPC observations share a simulated league.
    z = 1.96
    p = count / size
    middle = p + z*z/(2*size)
    half = z * math.sqrt(p*(1-p)/size + z*z/(4*size*size))
    scale = 1 + z*z/size
    return [round(max(0, (middle-half)/scale), 4), round(min(1, (middle+half)/scale), 4)]


def summary(rows, years):
    groups = defaultdict(list)
    for row in rows:
        cohort = row['plan']
        groups[f"{cohort}:all"].append(row)
        groups[f"{cohort}:{row['role']}"].append(row)
        groups[f"{cohort}:potential:{row['entry_potential']}"].append(row)
    result = {}
    for name, cohort in sorted(groups.items()):
        checkpoints = {}
        for year in (t for t in THRESHOLDS if t <= years):
            seen = sum(any(y <= year for y in p['outcomes'].values()) for p in cohort)
            active = [p for p in cohort if p['exit_year'] is None or p['exit_year'] > year]
            checkpoints[year] = dict(
                starting_cohort=len(cohort), observed=seen, fraction=round(seen / len(cohort), 4),
                wilson_descriptive_95=wilson(seen, len(cohort)),
                active_after_offseason=len(active),
                retired_without_outcome=sum(
                    p['exit_year'] is not None and p['exit_year'] <= year
                    and not any(y <= year for y in p['outcomes'].values()) for p in cohort),
                active_observed=sum(any(y <= year for y in p['outcomes'].values()) for p in active))
        result[name] = dict(
            players=len(cohort), checkpoints=checkpoints,
            outcomes=dict(sorted(Counter(key for row in cohort for key in row['outcomes']).items())))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', nargs='+', type=int, default=[42, 101])
    parser.add_argument('--years', type=int, default=20)
    parser.add_argument('--teams', type=int, default=12)
    parser.add_argument('--games', nargs=2, type=int, default=[143, 120])
    parser.add_argument('--role', choices=['B', 'P', 'alternate'], default='alternate')
    parser.add_argument('--plan', choices=['balanced', 'analysis'], default='balanced')
    args = parser.parse_args()
    if (args.years < 1 or args.teams < 2 or args.teams % 2 or min(args.games) < 2
            or len(set(args.seeds)) != len(args.seeds)):
        parser.error('years >= 1, even team count >= 2, both seasons >= 2 days and unique seeds required')
    rows = []
    for index, seed in enumerate(args.seeds):
        role = ('B', 'P')[index % 2] if args.role == 'alternate' else args.role
        rows.extend(audit_world(seed, args.years, args.teams, tuple(args.games), role, args.plan))
        print(f'completed seed={seed}, focus role={role}, plan={args.plan}', file=sys.stderr, flush=True)
    print(json.dumps(dict(config=vars(args), cohorts=summary(rows, args.years), careers=rows),
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
