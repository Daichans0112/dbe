"""Paired, single-input intervention in the pinned production match and market."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import mean, stdev
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

POSITIONS = ('C', '1B', '2B', '3B', 'SS', 'LF', 'CF', 'RF', 'DH')
PITCH_SLOTS = {'starter': 0, 'long': 6, 'middle': 9, 'closer': 12}
AXES = {'B': ('contact', 'power', 'eye', 'speed', 'field', 'aptitude', 'catching',
              'arm', 'durability', 'recovery', 'iq', 'aggression'),
        'P': ('strikeout', 'suppression', 'control', 'stamina', 'quickness', 'durability', 'recovery')}
DIRECT = {'aggression': 'aggr', 'durability': 'dur', 'quickness': 'quick'}
CORE = dict(contact=0, power=1, eye=2, strikeout=0, suppression=1, control=2)
STANDARDIZED = ('aggression', 'iq', 'durability')


def exchange(ability, axis, position, value):
    """Direct surgery on one field, with no training-side coupling."""
    if axis in CORE:
        ability['skill'][CORE[axis]] = value
    elif axis == 'aptitude':
        ability['apt'][position] = value
    else:
        ability[DIRECT.get(axis, axis)] = (value-50)/15 if axis in STANDARDIZED else value


def observe_match(pid, data, exposure, context):
    from match import season_steps
    tiers = iter(('first', 'farm'))

    def wrap(**kwargs):
        tier = next(tiers)
        tracker = data[tier]
        original = kwargs['daily']
        snapshot = None

        def daily(day, teams, roster):
            nonlocal snapshot
            original(day, teams, roster)
            snapshot = None
            for club, members in enumerate(roster):
                for role, gkey in (('B', 'bg'), ('P', 'pg')):
                    slot = next((j for j, a in enumerate(members[role]) if a['id'] == pid), None)
                    if slot is not None:
                        t = teams[club]
                        status = t['bi' if role == 'B' else 'pi'][slot]
                        tracker['roster_days'] += 1
                        tracker['injured_roster_days'] += status > day
                        if role == 'P':
                            tracker['designated_closer_days'] += slot == t['closer']
                            tracker['designated_setup_days'] += slot in t['setup']
                            tracker['long_slot_days'] += slot == 6
                            if exposure == 'trial' and context in ('long','middle') and slot >= 6:
                                # The production bullpen still checks health, use and game state.
                                t['trial_reliever'] = slot
                        snapshot = club, role, gkey, slot, Counter(t[role][slot]), t[gkey][slot], sum(t[gkey]), t['RA']
                        return

        steps = season_steps(**dict(kwargs, daily=daily))
        while True:
            try:
                day, teams = next(steps)
            except StopIteration as end:
                return end.value
            if snapshot is not None:
                club, role, gkey, slot, old, games, all_games, old_ra = snapshot
                t = teams[club]
                if t[gkey][slot] > games:
                    if role == 'B':
                        tracker['position_'+POSITIONS[t['line'].index(slot)]] += 1
                    else:
                        delta = Counter(t[role][slot])-old
                        if delta['GS']:
                            tracker['start_outs'] += delta['O']
                            tracker['starts'] += 1
                            if sum(t[gkey])-all_games > 1:
                                tracker['removed_starts'] += 1
                                tracker['removed_start_outs'] += delta['O']
                            if sum(t[gkey])-all_games == 1 and delta['O'] >= 24:
                                tracker['sole_pitcher_8plus_innings'] += 1
                                tracker['sole_pitcher_8plus_scoreless'] += t['RA'] == old_ra
                        else:
                            tracker['relief_outs'] += delta['O']
                            tracker['relief_games'] += 1
            yield day, teams
    return wrap


def metrics(player, result, awards, tracking, config, state):
    from awards import batting
    from career import exit_probabilities
    from contract_market import stage
    from retirement import farm_benchmarks
    first = player.records.get('2027:first', {})
    farm = player.records.get('2027:farm', {})
    stats = dict(first_games=first.get('G', 0), farm_games=farm.get('G', 0),
                 war=awards['war'].get(player.id, 0.),
                 promotions=sum(e.get('up') == player.id for e in result['events']),
                 demotions=sum(e.get('down') == player.id for e in result['events']))
    for tier, row in [('first', first), ('farm', farm)]:
        recorded = ('roster_days','injured_roster_days')
        if player.role == 'B':
            recorded += tuple('position_'+position for position in POSITIONS)
        else:
            recorded += ('designated_closer_days','designated_setup_days','long_slot_days','start_outs','starts',
                         'removed_starts','removed_start_outs','relief_games','relief_outs',
                         'sole_pitcher_8plus_innings','sole_pitcher_8plus_scoreless')
        for key in recorded:
            stats[f'{tier}_{key}'] = tracking[tier][key]
        if player.role == 'B':
            hits, ab, pa = batting(row)
            total_bases = sum(n*row.get(k, 0) for n,k in enumerate(('1B','2B','3B','HR'), 1))
            named = dict(pa=pa, hits=hits, average=hits/ab if ab else None,
                         obp=(hits+row.get('BB',0))/pa if pa else None,
                         slugging=total_bases/ab if ab else None,
                         defensive_out_pct=row.get('FO',0)/row['FCH'] if row.get('FCH') else None)
            for key in ('HR', 'R', 'RBI','BB','K','SB','CS','FCH','FO','FCE','FTE'):
                named[key] = row.get(key,0)
            named['expected_defensive_outs'] = row.get('FXO',0)/1_000_000
        else:
            outs = row.get('O',0)
            tracker = tracking[tier]
            named = dict(outs=outs, innings=outs/3, starts=row.get('GS',0),
                         average_outs_per_start=tracker['start_outs']/tracker['starts'] if tracker['starts'] else None,
                         start_exit_outs=tracker['removed_start_outs']/tracker['removed_starts'] if tracker['removed_starts'] else None,
                         era=27*row.get('ER',0)/outs if outs else None,
                         ra9=27*row.get('R',0)/outs if outs else None)
            for key in ('R','ER','K','BB','HR','SB','CS','SV','HLD','W','L'):
                named[key] = row.get(key,0)
        stats.update((f'{tier}_{key}',value) for key,value in named.items())

    from player_store import Player
    players = [Player(**p) for p in result['players']]
    benchmark = farm_benchmarks(players, 2027)
    voluntary, release = exit_probabilities(player, 2027, awards['war'],
        retirement_policy=state['retirement_policy'], benchmark=benchmark[player.role], season_days=config['games'])
    stats.update(voluntary_probability=voluntary, release_probability=release)
    state = dict(state, offseason={'result':result})
    offers = []
    def trace(row):
        if row['player'] == str(player.id):
            offers.append(row)
    market = stage(state, players, awards, trace=trace)
    salary = market['economy']['active'].get(str(player.id), {})
    stats.update(next_salary=salary.get('salary'), next_term=salary.get('end', 2027)-2027 if salary else None,
                 has_contract=int(bool(salary)), market_offer_count=len(market.get('options', [])))
    return dict(values=stats, batting_pitching_ledger={'first':first,'farm':farm},
                contract=dict(term=salary, exit=market['exits'].get(str(player.id)),
                              rights=market['rights'].get(str(player.id)), quotes=offers),
                league=result['leagues'])


def scenario(seed, context, config):
    import integrated
    from checkpoint import new
    from contracts import initialize
    from player_store import Player
    role = 'B' if context in POSITIONS else 'P'
    games = (config['games'], config['farm_games'])
    g = config['model'] == 'g'
    params = dict(seed=seed, world_seed=seed, teams=config['teams'], games=games,
                  foundation_policy=1, match_model=2 if g else 0, update6_model=int(g),
                  registration=config['economy']==3, day_zero_rules=True)
    with redirect_stdout(StringIO()):
        base = integrated.run(**params, stop_day=0)
    roster = base['rosters'][config['tier']][0][role]
    slot = POSITIONS.index(context) if role == 'B' else PITCH_SLOTS[context]
    pid = roster[slot]
    state = new(seed, config['teams'], games, foundation_policy=1, update6_model=int(g))
    state.update(focus=pid, economy_policy=config['economy'], valuation_policy=1, career_reentry=1, market_evidence=1)
    # Hold the birth contract constant across all perturbations.
    state['economy'] = initialize(state, [Player(**p) for p in base['players']])

    def measure(axis, value):
        from awards import evaluate
        frame = deepcopy(base)
        target = next(p for p in frame['players'] if p['id']==pid)
        if role == 'P':
            # Real save-trial tactic gives the desired closer preference. No
            # outing, starter assignment, or health is forced by this harness.
            closer = roster[slot if context=='closer' else PITCH_SLOTS['closer']]
            row = next(p for p in frame['players'] if p['id']==closer)
            row['ability']['event_tactic'] = dict(kind='save_trial', until=max(games)+1)
        exchange(target['ability'], axis, context, value)
        observations = {tier:Counter() for tier in ('first','farm')}
        with patch('integrated.season_steps',observe_match(pid,observations,config['exposure'],context)), redirect_stdout(StringIO()):
            result = integrated.run(**params, resume=frame, focus=pid)
        players = [Player(**p) for p in result['players']]
        awards = evaluate(players,2027,games[0],result['standings'],result['field_runs'],valuation_policy=1)
        return metrics(next(p for p in players if p.id==pid),result,awards,observations,config,state)

    return role, pid, measure


def produce(config):
    samples = []
    deltas = defaultdict(lambda:defaultdict(list))
    for context in config['contexts']:
        for seed in config['seeds']:
            role, pid, measure = scenario(seed,context,config)
            axes = config['axes'] or AXES[role]
            for axis in axes:
                if axis not in AXES[role] or (axis=='aptitude' and context=='DH'):
                    continue
                values = {}
                for base in config['baselines']:
                    for step in (0,*config['increments']):
                        value = base+step
                        if value not in values:
                            values[value] = measure(axis,value)
                        samples.append(dict(seed=seed,context=context,player=pid,axis=axis,
                                            baseline=base,step=step,result=values[value]))
                        if step:
                            for k, end in values[value]['values'].items():
                                start = values[base]['values'].get(k)
                                if end is not None and start is not None:
                                    deltas[context,axis,base,step][k].append(end-start)
    summary = [dict(context=context,axis=axis,baseline=base,step=step,values={
        metric:dict(n=len(values),delta=mean(values),between_seed_sd=stdev(values) if len(values)>1 else None)
        for metric,values in metrics.items()})
        for (context,axis,base,step),metrics in deltas.items()]
    definitions = dict(
        transition='Actual integrated match, production lineup and unmodified WAR/market. Same seed can diverge once a result changes.',
        exposure='Named role is initial position/slot; promotions, eligibility, actual role and games can differ. Pitch contexts use the existing save_trial preference for closer.',
        direct='Only the tested field is set. Raw IQ, aggression and durability use (value-50)/15; no clamp is injected into core ratings.',
        complete='Sole pitcher with at least 24 outs (8 IP); scoreless means opponent has zero runs.',
        start_exit_outs='Mean recorded outs at relief entry for pulled starters. Batters faced at exit are not recorded.',
        contract='Cleared next contract and retained focus choices, not an isolated scouting score. Amount is in millions of yen.',
        null='No denominator or no next contract. Paired statistics exclude missing values and report pair count.')
    return dict(definitions=definitions,samples=samples,paired_summary=summary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',default='3b2048c')
    p.add_argument('--contexts',nargs='+',choices=[*POSITIONS,*PITCH_SLOTS],default=[*POSITIONS,*PITCH_SLOTS])
    p.add_argument('--axes',nargs='+',choices=sorted(set(AXES['B'])|set(AXES['P'])))
    p.add_argument('--seeds',nargs='+',type=int,default=[101,202])
    p.add_argument('--baselines',nargs='+',type=int,default=[30,50,70,90])
    p.add_argument('--increments',nargs='+',type=int,default=[5,10,20])
    p.add_argument('--exposure',choices=('natural','trial'),default='natural',help='prioritize the tested long/middle arm only when the real bullpen calls for relief')
    p.add_argument('--teams',type=int,default=2)
    p.add_argument('--games',type=int,default=36)
    p.add_argument('--farm-games',type=int,default=30)
    p.add_argument('--tier',choices=('first','farm'),default='first')
    p.add_argument('--model',choices=('standard','g'),default='standard')
    p.add_argument('--economy',type=int,choices=(2,3),default=2)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if len(set(args.seeds))!=len(args.seeds) or len(set(args.contexts))!=len(args.contexts):
        p.error('seeds and contexts must be unique')
    if not (args.teams>=2 and args.teams%2==0 and args.games>=1 and args.farm_games>=1):
        p.error('need an even number of clubs and positive schedules')
    if (any(len(values)!=len(set(values)) for values in (args.baselines,args.increments)) or
        not all(0<=value<=100 for value in args.baselines) or not all(step>0 for step in args.increments)):
        p.error('choose distinct baseline values 0–100 and positive distinct step sizes')
    if args.axes and not any(axis in AXES['B' if role in POSITIONS else 'P'] for axis in args.axes for role in args.contexts):
        p.error('no axes applicable to these contexts')
    revision = subprocess.check_output(['git','rev-parse',args.revision],text=True).strip()
    raw = subprocess.check_output(['git','show',f'{revision}:engine_bundle.json'])
    config = vars(args).copy()
    config.pop('output')
    config['revision'] = revision
    config['bundle_sha256'] = sha256(raw).hexdigest()
    with TemporaryDirectory() as tmp:
        for name, source in json.loads(raw).items():
            if Path(name).name!=name or not name.endswith('.py'):
                raise ValueError(f'invalid module name {name}')
            (Path(tmp)/name).write_text(source)
        sys.path.insert(0,tmp)
        result = produce(config)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(config=config,**result),ensure_ascii=False,indent=2,allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
