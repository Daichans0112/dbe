"""Aggregate ASR samples and validate the denominators before reporting."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean


def summarize(samples):
    counts = defaultdict(Counter)
    ledgers = []
    panels = defaultdict(dict)
    for sample in samples:
        fixed = sample['fixed']
        if sample['config'].get('coupled_pa') and sample['config'].get('mechanisms'):
            probes={(row['seed'],row['role'],row.get('mechanism'),row.get('choice')):Counter(row['counts'])
                    for row in fixed if 'mechanism' in row}
            for seed in sample['config']['seeds']:
                if not probes:
                    continue
                for role, axis, unchanged in (
                    ('B','gap_contact',('K','BB','HR','OUT','ROE')),
                    ('P','breaking_quality',('BB',)),
                    ('P','contact_management',('K','BB')),
                ):
                    flat=probes[seed,role,'flat',None]
                    altered=probes[seed,role,'pure_axis',axis]
                    if any(flat[k]!=altered[k] for k in unchanged):
                        raise ValueError(f'unexpected cross-effect from {axis}')
        for row in fixed:
            totals = Counter(row['counts'])
            if sum(totals.values()) != row['pa']:
                raise ValueError('fixed PA total does not match outcome counts')
            key = (row['role'],row['system'],row.get('mechanism','shape'), row.get('choice',row.get('shape','')))
            counts[key].update(totals)
        for world in sample['worlds']:
            seed, system, years = world['seed'],world['system'],world['years']
            candidate_ids=set()
            selected=Counter()
            for recruit in world['rookies']:
                candidates={v['id'] for v in recruit['candidates']}
                if len(candidates)!=sample['config']['rookie_pool'] or recruit['winner'] not in candidates or candidate_ids & candidates:
                    raise ValueError('rookie identities were reused or the winner was not in the pool')
                candidate_ids.update(candidates)
                best=max(recruit['candidates'],key=lambda row:(row['observed'],-row['id']))
                if best['id']!=recruit['winner']:
                    selected['noise_changed_choice']+=1
                selected[recruit['role']]+=1
            if sample['config']['rookie_pool'] and len(world['rookies']) != sum(y['events'].get('rookie',0) for y in years):
                raise ValueError('rookie audit and committed recruitment event counts differ')
            ledgers.append(dict(seed=seed,system=system,years=len(years),menus=sample['config']['menus'],
                pa=sum(y['pa'] for y in years),avg=mean(y['avg'] for y in years),
                hr=sum(y['hr'] for y in years),strikeouts=sum(y['k'] for y in years),
                walks=sum(y['bb'] for y in years),rookies=len(world['rookies']),candidates=len(candidate_ids),
                selection=selected,final=years[-1]['active'],tails=years[-1]['primitive_tails'],
                salary=years[-1]['salary'],budgets=[y['market']['primary'] for y in years]))
            if sample['config']['menus'] is None:
                continue
            config=tuple(sample['config']['menus'])
            for role, roster in years[-1]['panel'].items():
                original={row['id'] for row in years[0]['panel'][role]}
                if original!={row['id'] for row in roster}:
                    raise ValueError('cohort membership changed or retired players were dropped')
                career=defaultdict(Counter)
                for y in years:
                    for row in y['panel'][role]:
                        career[row['id']].update(row['first'])
                panels[seed,system,role][config]={row['id']:{**row,'career':career[row['id']]} for row in roster}

    paired=[]
    for (seed,system,role), grouped in sorted(panels.items()):
        if len(grouped)!=2:
            continue
        (arm1, before),(arm2, after)=sorted(grouped.items())
        if before.keys()!=after.keys():
            raise ValueError('paired arms used different players')
        ids=sorted(before)
        keys=tuple(before[ids[0]]['profile'])
        survivors=[i for i in ids if all(players[i]['league'] in ('first','farm') for players in (before,after))]
        before_status=Counter(p['league'] for p in before.values())
        after_status=Counter(p['league'] for p in after.values())
        def rates(players):
            out=Counter()
            for v in players.values():
                out.update(v['career'])
            hits=sum(out[k] for k in ('1B','2B','3B','HR'))
            ab=hits+sum(out[k] for k in ('K','OUT','DP','ROE'))
            pa=ab+out['BB']+out['SF']
            return dict(games=out['G'],pa=pa,hr=out['HR'],bb=out['BB'],k=out['K'],outs=out['O'],er=out['ER'])
        paired.append(dict(seed=seed,system=system,role=role,before=arm1,after=arm2,n=len(ids),
            joint_survivors=len(survivors), status=[before_status,after_status],
            profile_delta={k:mean(after[i]['profile'][k]-before[i]['profile'][k] for i in ids) for k in keys},
            survivor_delta={k:mean(after[i]['profile'][k]-before[i]['profile'][k] for i in survivors)
                            for k in keys} if survivors else {},
            career_first=[rates(before),rates(after)]))

    fixed=[dict(role=k[0],system=k[1],kind=k[2],case=k[3],pa=sum(out.values()),counts=out)
           for k,out in sorted(counts.items())]
    return dict(fixed=fixed,worlds=ledgers,paired=paired)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    def read(path):
        if path.suffix=='.gz':
            from gzip import open as gzip_open
            with gzip_open(path,'rt') as handle:
                return json.load(handle)
        return json.loads(path.read_text())
    args.output.write_text(json.dumps(summarize([read(p) for p in args.inputs]),
                                      ensure_ascii=False,indent=2,allow_nan=False)+'\n')
