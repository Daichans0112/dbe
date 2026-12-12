"""Read-only instrumentation of natural r12m careers and the awakening guard."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from simulation_lab import advance_season

BASELINE = '3b2048ca5a626f8d6cc64ed3ad0009ff886d9803'
ACTIVE = ('first', 'farm')
BASIC = ('skill_breakthrough', 'potential_breakthrough')


def outcome_kind(record):
    return record.get('name', record['kind'])


def trait_counts(players):
    counts = defaultdict(Counter)
    for player in players:
        for axis, value in player['ability']['traits'].items():
            counts[axis][value] += 1
    return {axis: dict(values) for axis, values in counts.items()}


def first_team_usage(player, season, schedule):
    """Audit threshold, independently of product awards and contract rules."""
    record = player['records'].get(f'{season}:first', {})
    games = record.get('G', 0)
    eligible = games * 143 >= schedule * (30 if player['role'] == 'B' else 25)
    if player['role'] == 'P':
        eligible |= record.get('GS', 0) * 143 >= schedule * 12
    return games, eligible


def career_totals(player):
    totals = Counter()
    for key, record in player['records'].items():
        if key.endswith(':first'):
            totals.update(record)
    common = dict(first_games=totals['G'], first_starts=totals['GS'])
    if player['role'] == 'B':
        return dict(common, hits=sum(totals[key] for key in ('1B', '2B', '3B', 'HR')),
                    home_runs=totals['HR'], stolen_bases=totals['SB'])
    return dict(common, outs=totals['O'], strikeouts=totals['K'], wins=totals['W'],
                saves=totals['SV'], runs=totals['R'])


def audit(seed, args):
    from awakening import awaken, candidates
    from browser_bridge import Bridge, current_players

    bridge = Bridge()
    entries = {}
    worlds = []
    observations = {}

    def capture(year):
        active = [p for p in current_players(bridge.state) if p['league'] in ACTIVE]
        known = []
        for p in active:
            profile = p['ability']['profile']
            if p['id'] not in entries and profile.get('entry_route', '不明') != '不明':
                a = p['ability']
                entries[p['id']] = dict(id=p['id'], entry_year=year, role=p['role'],
                    entry_age=a['age'], route=profile['entry_route'], traits=dict(a['traits']),
                    entry_skill=a['skill'][:], entry_talent=a['talent'][:], annual=[])
                known.append(p)
        return dict(year=year, active=len(active), active_traits=trait_counts(active),
                    new_entries=len(known), new_entry_traits=trait_counts(known))

    def observe(player, year, age, peak, *, world_seed=None):
        if player.id in entries:
            a = player.ability
            prior = a.get('secret_awakenings', [])
            # A shallow copy is sufficient: eligibility only lazily inserts
            # a latent dictionary, without updating already-initialized fields.
            options = candidates(dict(a), age, peak)
            special = sorted({kind for kind, axis in options if axis is None})
            basic = sorted({kind for kind, axis in options if axis is not None})
            row = dict(age=age, basic=basic, special=special,
                       prior=outcome_kind(prior[0]) if prior else None)
            if player.id in observations:
                raise AssertionError('duplicate committed awakening visit')
            observations[player.id] = row
        return awaken(player, year, age, peak, world_seed=world_seed)

    def step(action):
        if action['op'] == 'finish':
            # Preview uses the same production code. Count only the final
            # committed offseason call, never preparation and choices.
            with patch('awakening.awaken', observe):
                bridge.step(action)
        else:
            bridge.step(action)

    with open(os.devnull, 'w') as sink, redirect_stdout(sink):
        bridge.step(dict(op='new', seed=seed, role=args.focus_role, teams=args.teams,
                         games=args.games, update6_model=int(args.mode != 'default'),
                         development_depth=int(args.mode == 'depth'), economy_policy=args.economy))
        engine = bridge.state['engine']
        worlds.append(capture(bridge.state['next_year']))
        for _ in range(args.years):
            season = bridge.state['next_year']
            observations.clear()
            advance_season(bridge, step)
            for p in current_players(bridge.state):
                entry = entries.get(p['id'])
                if entry is None or 'exit_year' in entry:
                    continue
                annual = dict(year=season, age=p['ability']['age'], league=p['league'],
                              skill=p['ability']['skill'][:])
                games, mainstay = first_team_usage(p, season, args.games[0])
                annual.update(first_games=games, qualified_first_season=mainstay,
                              awakening_check=observations.get(p['id']))
                entry['annual'].append(annual)
                if p['league'] == 'retired':
                    entry['exit_year'] = season
                entry['final'] = career_totals(p)
                entry['final_league'] = p['league']
                entry['awakenings'] = [dict(kind=outcome_kind(event), year=event['year'])
                                       for event in p['ability'].get('secret_awakenings', [])]
                if len(entry['awakenings']) > 1:
                    raise AssertionError('unexpected multiple awakenings')
                for event in entry['awakenings']:
                    if event['year'] == season:
                        assert annual['awakening_check'] and annual['awakening_check']['prior'] is None
                        event['age'] = annual['awakening_check']['age']
                    else:
                        old = next((s for s in entry['annual'] if s['year'] == event['year']), None)
                        event['age'] = old['awakening_check']['age'] if old else None
            worlds.append(capture(season + 1))

    return dict(seed=seed, engine=engine, checkpoints=worlds, careers=list(entries.values()))


def summarize(world, end_year):
    cohorts = defaultdict(list)
    for e in world['careers']:
        if e['annual']:
            cohorts['all_followed'].append(e)
            cohorts[f"all_followed:{e['role']}"].append(e)
        if e['entry_year'] == 2027:
            cohorts['full_opening'].append(e)
            cohorts[e['role']].append(e)
            for axis, name in e['traits'].items():
                cohorts[f'{axis}:{name}'].append(e)
            cohorts[f"learning:{e['traits']['learning']}|longevity:{e['traits']['longevity']}"].append(e)

    groups = {}
    for name, entries in sorted(cohorts.items()):
        completed = [e for e in entries if 'exit_year' in e]
        awakened = [e for e in entries if e.get('awakenings')]
        early_basic = [e for e in awakened if e['awakenings'][0]['kind'] in BASIC]
        later_visits = eligible_any = eligible_special = blocked_seasons = eligible_then_blocked = 0
        age_eligibility = defaultdict(Counter)
        eligible_subtypes = Counter()
        blocked_subtypes = Counter()
        awakenings = Counter()
        for e in entries:
            for event in e.get('awakenings', []):
                awakenings[f"{event['kind']}@{event['age']}"] += 1
            blocked_any = False
            for year in e['annual']:
                check = year['awakening_check']
                if check is None:
                    continue
                eligible = bool(check['basic'] or check['special'])
                unawakened = check['prior'] is None
                blocked = bool(check['prior'] in BASIC and check['special'])
                row = age_eligibility[check['age']]
                row.update(visits=1, eligible=int(eligible and unawakened),
                           special_eligible=int(bool(check['special']) and unawakened),
                           blocked_special=int(blocked))
                if unawakened:
                    eligible_subtypes.update(f"{kind}@{check['age']}" for kind in check['basic']+check['special'])
                if blocked:
                    blocked_subtypes.update(f"{kind}@{check['age']}" for kind in check['special'])
                eligible_any += eligible and unawakened
                eligible_special += bool(check['special']) and unawakened
                later_visits += check['prior'] in BASIC
                blocked_seasons += blocked
                blocked_any |= blocked
            eligible_then_blocked += blocked_any
        totals = defaultdict(list)
        curve = defaultdict(list)
        final_stats = ('first_games','first_starts','hits','home_runs','stolen_bases',
                       'outs','strikeouts','wins','saves','runs')
        for e in entries:
            for stat in final_stats:
                if stat in e['final']:
                    totals[stat].append(e['final'][stat])
            curve[e['entry_age']].append(mean(e['entry_skill']))
            for season in e['annual']:
                if season['league'] != 'retired':
                    curve[season['age']].append(mean(season['skill']))
        groups[name] = dict(n=len(entries), end_year=end_year, completed=len(completed),
            censored=len(entries)-len(completed), awakened=len(awakened),
            completed_awakened=sum(bool(e.get('awakenings')) for e in completed),
            observed_fraction=len(awakened)/len(entries),
            completed_observed_fraction=(sum(bool(e.get('awakenings')) for e in completed)/len(completed)
                                         if completed else None),
            followup_player_years=sum(len(e['annual']) for e in entries),
            completed_age_mean=mean(e['annual'][-1]['age'] for e in completed) if completed else None,
            any_first_team=sum(e['final']['first_games']>0 for e in entries),
            sustained_first_team=sum(sum(s['qualified_first_season'] for s in e['annual'])>=2 for e in entries),
            eligible_player_years=eligible_any, special_eligible_player_years=eligible_special,
            prior_basic=len(early_basic), post_basic_player_years=later_visits,
            blocked_special_player_years=blocked_seasons, basic_reaching_later_special_gate=eligible_then_blocked,
            fraction_basic_reaching_later_special_gate=(eligible_then_blocked/len(early_basic) if early_basic else None),
            eligible_by_type_and_age=dict(eligible_subtypes), blocked_special_by_type_and_age=dict(blocked_subtypes),
            by_age={age: dict(counts) for age, counts in sorted(age_eligibility.items())},
            awakenings_by_type_and_age=dict(awakenings),
            observed_first_team_totals_mean={stat:mean(values) for stat,values in totals.items()},
            observed_skill_curve={age:dict(n=len(values),mean=mean(values))
                                  for age,values in sorted(curve.items())})
    return groups


def guard_case():
    """Controlled test of the actual one-per-career guard, not a population."""
    from awakening import PAST_LIFE, awaken, candidates, commit
    from browser_bridge import Bridge, current_players
    from player_store import Player

    b = Bridge()
    b.step(dict(op='new', seed=1201, role='B', teams=2, games=(36,30)))
    trial = Player(**next(p for p in current_players(b.state) if p['id'] == b.state['focus']))
    trial.ability.update(skill=[110.,110.,110.], talent=[110.,110.,110.],
                         latent=dict(learning=71.,adaptation=80.,innovation=0.))
    trial.ability['traits']['body'] = 'glass'
    age, peak, year = 30, 28, 2039
    assert candidates(trial.ability, age, peak) == [(PAST_LIFE,None)]
    trial.ability.pop('secret_awakenings', None)
    for seed in range(1000):
        control = deepcopy(trial)
        event = awaken(control, year, age, peak, world_seed=seed)
        if event:
            break
    else:
        raise AssertionError('no qualifying production seed')
    treated = deepcopy(trial)
    # Make the same game-skill state by undoing only this demonstration's
    # fixture mutation. Vary exactly the presence of an earlier basic record.
    treated.ability['skill'][0] = 75.
    assert ('skill_breakthrough',0) in candidates(treated.ability,age-1,peak)
    prior = commit(treated.ability, year-1, 'skill_breakthrough', 0, Random(4))
    treated.ability['skill'] = trial.ability['skill'][:]
    treated.ability['talent'] = trial.ability['talent'][:]
    treated.ability['secret_awakenings'] = [prior]
    assert candidates(treated.ability, age, peak) == [(PAST_LIFE,None)]
    assert awaken(treated, year, age, peak, world_seed=seed) is None
    return dict(seed=seed, age=age, year=year, gate=PAST_LIFE, unblocked=event['secret']['name'],
                prior_basic_blocks=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',default=BASELINE)
    p.add_argument('--seeds',nargs='+',type=int,default=[13001, 13002])
    p.add_argument('--years',type=int,default=12)
    p.add_argument('--teams',type=int,default=12)
    p.add_argument('--games',nargs=2,type=int,default=(143,120))
    p.add_argument('--focus-role',choices=('B','P'),default='B')
    p.add_argument('--mode',choices=('default','g','depth'),default='default')
    p.add_argument('--economy',choices=(2,3),type=int,default=2)
    p.add_argument('--guard-only',action='store_true')
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if not (args.years>0 and args.teams>=2 and args.teams%2==0 and min(args.games)>0
            and len(args.seeds)==len(set(args.seeds))):
        p.error('require unique seeds, positive years/games, and even teams >= 2')
    repo = Path(__file__).resolve().parents[1]
    revision = subprocess.check_output(['git','rev-parse','--verify','--end-of-options',
                                        args.revision+'^{commit}'],cwd=repo,text=True).strip()
    raw = subprocess.check_output(['git','show',revision+':engine_bundle.json'],cwd=repo)
    config = {k:v for k,v in vars(args).items() if k!='output'}
    with TemporaryDirectory(prefix='dbe-ability-career-') as temp:
        for name, source in json.loads(raw).items():
            if Path(name).name != name or not name.endswith('.py'):
                raise ValueError(f'unexpected source {name}')
            (Path(temp)/name).write_text(source,encoding='utf-8')
        sys.path.insert(0,temp)
        guard = guard_case()
        worlds = []
        if not args.guard_only:
            for seed in args.seeds:
                world = audit(seed,args)
                world['cohorts'] = summarize(world,2026+args.years)
                worlds.append(world)
                print(f'completed seed={seed}',file=sys.stderr,flush=True)
    output = dict(revision=revision,engine_sha256=sha256(raw).hexdigest(),
                  python=platform.python_version(),config=config,guard=guard,worlds=worlds)
    args.output.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
