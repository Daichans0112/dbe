"""Validate and aggregate the research runner's JSONL measurements."""
import argparse
from collections import Counter
import json
from math import isclose
from pathlib import Path


def inspect(path):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    probes = {(x['seed'],x['role']):x for x in rows if x.get('route_probe')}
    worlds = [x for x in rows if not x.get('route_probe')]
    if not worlds or len(probes)!=len(worlds):
        raise ValueError(f'incomplete research evidence in {path}')
    for world in worlds:
        probe = probes[world['seed'],world['role']]
        assert probe['mentor_gain']>0 and probe['independent_sessions']==1 and probe['match_exposure']>0
        c = Counter(world['counters'])
        assert isclose(c['requested'], c['primary']+c['unused'], abs_tol=1e-5)
        assert isclose(c['unused'], c['true_room_unused']+c['allocation_unused'], abs_tol=1e-5)
        assert c['annual_developed']>0 and c['pre_market_settled']>=c['annual_developed']
        assert c['match_learning_exposure']>0 and c['secondary']>0
        assert all(len(season['state_hash'])==64 for season in world['seasons'])
        assert world['lifetime_n']>=max(world['lifetime_tail'].values())
        assert sum(s['events'].get('rookie',0) for s in world['seasons'])==world['recruits']
    return worlds


def summarize(worlds):
    groups={}
    for world in worlds:
        key=(world['balance'],world['tail'],world['secondary_model'],world['menus'])
        groups.setdefault(key,[]).append(world)
    result=[]
    for group, samples in sorted(groups.items()):
        totals=Counter()
        events=Counter()
        tails=Counter()
        for row in samples:
            totals.update(row['counters'])
            tails.update(row['lifetime_tail'])
            for year in row['seasons']:
                events.update(year['events'])
        n=sum(row['lifetime_n'] for row in samples)
        result.append(dict(config=group,n=n,worlds=len(samples),years=sum(len(x['seasons']) for x in samples),
            tail=tails, above_100_pct=100*tails['100']/n,max=max(x['lifetime_max'] for x in samples),
            ge120=sum(x['lifetime_ge120'] for x in samples), counters=totals, events=events))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--replay',action='store_true')
    args=p.parse_args()
    samples=[inspect(path) for path in args.files]
    if args.replay:
        if len(samples)!=2:
            p.error('replay requires uninterrupted and restored output')
        assert samples[0]==samples[1], 'restored world or its committed counters diverged'
    print(json.dumps(summarize(samples[0] if args.replay else [w for s in samples for w in s]),
                     ensure_ascii=False,indent=2,allow_nan=False))
