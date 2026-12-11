"""Summarize the documented entrant cohorts from growth_experiment_audit.py."""
import argparse
import gzip
import json
from itertools import chain
from pathlib import Path
from statistics import mean


def average(values):
    values = list(values)
    return round(mean(values), 4) if values else None


def chance(rows, predicate):
    return dict(count=sum(predicate(row) for row in rows), total=len(rows))


def cohort(careers, horizon, through):
    eligible = [row for row in careers if row['entry_year'] + horizon - 1 <= through]
    return chance(eligible, lambda row: len(row['seasons']) >= horizon
                  and row['seasons'][horizon - 1]['status'] in ('first', 'farm'))


def cut_summary(seasons):
    return dict(n=len(seasons), age=average(s['age'] for s in seasons),
                tenure=average(s['tenure'] for s in seasons),
                unrealized=average(s['premarket_gap'] for s in seasons))


def experience(seasons):
    signed_types = {'contract_signed','contract_renewed','contract_fa','contract_requested'}
    signed = [s for s in seasons if signed_types.intersection(s['events'])]
    return dict(n=len(seasons), growth=average(s['growth'] for s in seasons),
                promotion=chance(seasons, lambda s: s['promoted']),
                first_appearance=chance(seasons, lambda s: s['first_games'] > 0),
                season_war=average(s['war'] for s in seasons),
                contract_change=dict(count=len(signed),total=len(seasons)),
                new_contract_salary_million=average(s['next_salary'] for s in signed if s['next_salary'] is not None),
                next_salary_million=average(s['next_salary'] for s in seasons if s['next_salary'] is not None))


def summarize(worlds):
    careers = list(chain.from_iterable(world['careers'].values() for world in worlds))
    through = min(world['annual'][-1]['year'] for world in worlds)
    seasons = [dict(s, tenure=s['year']-row['entry_year']+1, role=row['role'])
               for row in careers for s in row['seasons']]
    result = dict(entrants=len(careers), player_seasons=len(seasons), mobility={},
                  league={key: average(y['league'][key] for w in worlds for y in w['annual'])
                          for key in ('avg','era','ops','runs')})
    result['active_skill_mean'] = average(y['skill_mean'] for w in worlds for y in w['annual'])
    result['ss_active_player_seasons'] = sum(y['ss'] for w in worlds for y in w['annual'])
    result['rapid_gain_axes'] = dict(count=sum(y['gain10'] for w in worlds for y in w['annual']),
                                     total=sum(y['gain_axes'] for w in worlds for y in w['annual']))
    for key in ('played_first','initial_n','total_mobility','axis_mobility','bottom_n'):
        result['mobility'][key] = sum(w[key] for w in worlds)
    for key in ('initial', 'entry_ceiling'):
        ordered = sorted(careers,key=lambda r:r[key])
        groups = [ordered[i*len(ordered)//4:(i+1)*len(ordered)//4] for i in range(4)]
        result[key] = [dict(range=[round(g[0][key], 2), round(g[-1][key], 2)],
                            survival={h:cohort(g,h,through) for h in (1,3,5,10)})
                       for g in groups if g]
    result['talent'] = {}
    for talent in sorted({row['talent'] for row in careers}):
        group = [row for row in careers if row['talent']==talent]
        result['talent'][talent] = dict(n=len(group),peak=average(r['peak'] for r in group),
            first_appearance=chance(group, lambda r:r['games']>0),
            survival_5=cohort(group,5,through))
    result['cuts'] = {}
    for name, predicate in {
        'all_release': lambda s:'release' in s['events'],
        'released_and_resigned': lambda s:'release' in s['events'] and 'contract_signed' in s['events'],
        'release_then_no_offer': lambda s:{'release','no_offer_retire'}.issubset(s['events']),
        'other_no_offer': lambda s:'no_offer_retire' in s['events'] and 'release' not in s['events'],
        'under_25_release': lambda s:'release' in s['events'] and s['age']<25,
        'voluntary': lambda s:'voluntary_retire' in s['events'],
    }.items():
        result['cuts'][name] = cut_summary([s for s in seasons if predicate(s)])
    result['role'] = {}
    for role in ('B','P'):
        role_seasons = [s for s in seasons if s['role']==role]
        # Conditioning on an active contract after the season prevents dead
        # careers from being counted as zero growth in the experience contrast.
        retained = [s for s in role_seasons if s['status'] in ('first','farm') and s['first_games']==0]
        count = 20 if role=='B' else 8
        lower = [s for s in retained if s['farm_games']<count]
        higher = [s for s in retained if s['farm_games']>=count]
        if role=='P':
            higher.extend(s for s in lower if s['farm_outs']>=30)
            lower = [s for s in lower if s['farm_outs']<30]
        ordered = sorted(role_seasons,key=lambda s:s['specialization'])
        quarter = len(ordered)//4
        result['role'][role] = dict(
            lower_farm_workload=experience(lower), higher_farm_workload=experience(higher),
            lowest_specialization_quartile=experience(ordered[:quarter]),
            highest_specialization_quartile=experience(ordered[len(ordered)-quarter:]))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit',type=Path)
    file=parser.parse_args().audit
    with (gzip.open(file,'rt') if file.suffix=='.gz' else file.open()) as source:
        worlds=json.load(source)
    print(json.dumps({model:summarize([w for w in worlds if w['experiment']==model])
                      for model in sorted({w['experiment'] for w in worlds})},indent=2))
