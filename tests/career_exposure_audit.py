"""Real league simulation audit for rarity, including retirement as a competing outcome.

Example: PYTHONPATH=extracted python tests/career_exposure_audit.py --seeds 42 101
"""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

from awakening import IMMORTAL, INSIGHT, PAST_LIFE, SECOND_ORIGIN, awaken, awakening_key, candidates
from technology import LEGENDARY
from checkpoint import new
from daily_checkpoint import advance_days
from offseason import finish


THRESHOLDS = (5, 10, 20)
AWAKENING_SUBTYPES = (IMMORTAL, INSIGHT, PAST_LIFE, SECOND_ORIGIN,
                     'genius_awakening', 'potential_breakthrough', 'skill_breakthrough')


def known_subtypes(roles):
    kinds = {f'awakening:{name}' for name in AWAKENING_SUBTYPES}
    for role in roles:
        kinds.update(f'legendary:{action}:{name}'
                     for _, name, _ in LEGENDARY[role]
                     for action in ('invent', 'learn', 'revive'))
    return kinds


def evidence(ability):
    """Both historical acquisition and retained techniques are observable."""
    outcomes = {f"awakening:{s.get('name', s['kind'])}" for s in ability.get('secret_awakenings', [])}
    for row in ability.get('technology_history', []):
        tech = row['technology']
        if row['event'] in ('invent', 'learn', 'revive') and tech.get('legendary'):
            outcomes.add(f"legendary:{row['event']}:{tech['name']}")
    return outcomes


def audit_world(seed, years, teams, games, role, plan, checkpoint=None, *, retirement_policy=None):
    # Same first documented rookie and first day as the career bridge.
    with redirect_stdout(StringIO()):
        state = advance_days(new(seed, teams, games, retirement_policy=retirement_policy), 1, True)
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

    exposure = {}

    def observe(player, year, age, peak, *, world_seed=None):
        if player.id in rookies and not player.ability.get('secret_awakenings'):
            eligible = len(candidates(dict(player.ability), age, peak))
            if eligible:
                exposure[player.id] = (eligible, awakening_key(player, year, age, world_seed))
        return awaken(player, year, age, peak, world_seed=world_seed)

    for year in range(1, years + 1):
        # Normal engine, fixed training, accept offseason offers by default.
        # No custom retirement logic, guaranteed rewards or manual rest.
        exposure.clear()
        with redirect_stdout(StringIO()), patch('awakening.awaken', side_effect=observe):
            state = finish(advance_days(state, max(games), True))
        if checkpoint is not None:
            checkpoint(year, state)
        for player in state['players']:
            row = rookies.get(player['id'])
            if row is None or row['exit_year'] is not None:
                continue
            a = player['ability']
            offered,key = exposure.get(player['id'], (0,None))
            row['annual'].append(dict(year=year, age=a['age'], league=player['league'],
                eligible_at_draw=offered, awakening_key=key,
                skill_mean=round(sum(a['skill'])/len(a['skill']), 3),
                eligible_next=len(candidates(dict(a), a['age'], a['peak'])) if player['league'] != 'retired' else None))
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
        groups['entrants:all'].append(row)
        groups[f"entrants:{row['role']}"].append(row)
        groups[f"{cohort}:all"].append(row)
        groups[f"{cohort}:{row['role']}"].append(row)
        groups[f"{cohort}:potential:{row['entry_potential']}"].append(row)
    result = {}
    for name, cohort in sorted(groups.items()):
        checkpoints = {}
        subtypes = known_subtypes({row['role'] for row in cohort})
        subtypes.update(label for p in cohort for label in p['outcomes'])
        for year in (t for t in THRESHOLDS if t <= years):
            seen = sum(any(y <= year for y in p['outcomes'].values()) for p in cohort)
            active = [p for p in cohort if p['exit_year'] is None or p['exit_year'] > year]
            eligible = sum(any(r.get('eligible_at_draw',0) and r['year']<=year
                               for r in p['annual']) for p in cohort)
            active_seen = sum(any(y <= year for y in p['outcomes'].values()) for p in active)
            entrant_subtypes = Counter(label for p in cohort for label, y in p['outcomes'].items() if y <= year)
            active_subtypes = Counter(label for p in active for label, y in p['outcomes'].items() if y <= year)
            checkpoints[year] = dict(
                starting_cohort=len(cohort), observed=seen, fraction=round(seen / len(cohort), 4),
                wilson_descriptive_95=wilson(seen, len(cohort)),
                active_after_offseason=len(active),
                retired_without_outcome=sum(
                    p['exit_year'] is not None and p['exit_year'] <= year
                    and not any(y <= year for y in p['outcomes'].values()) for p in cohort),
                active_observed=active_seen,
                entrants_ever_awakening_eligible=eligible,
                fraction_among_still_active=round(active_seen / len(active), 4) if active else None,
                subtype_rates={label: dict(entrants_observed=entrant_subtypes[label], entrants_total=len(cohort),
                                         entrant_fraction=round(entrant_subtypes[label] / len(cohort), 4),
                                         active_observed=active_subtypes[label], active_total=len(active),
                                         active_fraction=round(active_subtypes[label] / len(active), 4) if active else None)
                               for label in sorted(subtypes)})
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
    parser.add_argument('--retirement-policy', type=int, choices=(1,2))
    parser.add_argument('--backup-at', type=int, help='Export one completed season checkpoint')
    parser.add_argument('--backup-file', type=Path)
    args = parser.parse_args()
    if args.backup_at is not None or args.backup_file is not None:
        if not (args.backup_file and args.backup_at and 1 <= args.backup_at <= args.years
                and len(args.seeds) == 1):
            parser.error('backup requires one seed, a reachable --backup-at and --backup-file')

    def checkpoint(year, state):
        if year == args.backup_at:
            payload = dict(format='DBE-slots-1', slots={'auto':json.dumps(state,allow_nan=False)})
            args.backup_file.write_text(json.dumps(payload), encoding='utf-8')
    if (args.years < 1 or args.teams < 2 or args.teams % 2 or min(args.games) < 2
            or len(set(args.seeds)) != len(args.seeds)):
        parser.error('years >= 1, even team count >= 2, both seasons >= 2 days and unique seeds required')
    rows = []
    for index, seed in enumerate(args.seeds):
        role = ('B', 'P')[index % 2] if args.role == 'alternate' else args.role
        rows.extend(audit_world(seed, args.years, args.teams, tuple(args.games), role, args.plan, checkpoint, retirement_policy=args.retirement_policy))
        print(f'completed seed={seed}, focus role={role}, plan={args.plan}', file=sys.stderr, flush=True)
    print(json.dumps(dict(config={k:v for k,v in vars(args).items() if k not in ('backup_at','backup_file')}, cohorts=summary(rows, args.years), careers=rows),
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
