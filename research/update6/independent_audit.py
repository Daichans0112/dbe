"""Independent comparison of ASR integrated JSON-line results.
No engine imports or writes. Usage: python independent_audit.py logs/*.txt
Results are descriptive, never an automatic adoption decision.
"""
import json, sys, math
from collections import defaultdict
from statistics import mean

def read(paths):
    for path in paths:
        with open(path,encoding='utf-8') as f:
            for line in f:
                start=line.find('{"seed":')
                if start<0:continue
                try:r=json.JSONDecoder().raw_decode(line[start:])[0]
                except ValueError:continue
                if 'seasons' in r and 'counters' in r:yield r

def audit(rows):
    groups=defaultdict(list); seen=set()
    for r in rows:
        mode=r.get('tail',r.get('balance',r.get('secondary_model','unknown')))
        key=(mode,r['seed'],r['role'])
        if key in seen:raise ValueError(f'duplicate world: {key}')
        seen.add(key);groups[mode].append(r)
    result={}
    for mode, worlds in groups.items():
        c=defaultdict(float)
        for r in worlds:
            for k,v in r['counters'].items():
                if isinstance(v,(int,float)):
                    if not math.isfinite(v):raise ValueError(k)
                    c[k]+=v
        req=c['requested']; gain=c['primary'];unused=c['unused']
        if abs(req-gain-unused)>1e-4:raise ValueError('unreconciled primary ledger')
        n=sum(r.get('lifetime_n',0) for r in worlds)
        tails={str(t):sum(r.get('lifetime_tail',{}).get(str(t),0) for r in worlds) for t in (90,100,110,120)}
        if n and not n>=tails['90']>=tails['100']>=tails['110']>=tails['120']>=0:raise ValueError('invalid tails')
        seasons=[s for r in worlds for s in r['seasons']]
        result[mode]=dict(worlds=len(worlds),world_years=len(seasons),
            seeds=sorted({r['seed'] for r in worlds}),
            unused_fraction=unused/req if req else None,
            primary=gain,secondary=c['secondary'],
            room_unused=c.get('true_room_unused'),allocation_recovered=c.get('allocation_recovered'),
            observed_ids=n or None,strict_tails=tails if n else None,
            over100_fraction=tails['100']/n if n else None,
            max_ability=max((r.get('lifetime_max',0) for r in worlds),default=0) if n else None,
            mean_ops=mean(s['league']['ops'] for s in seasons),
            mean_era=mean(s['league']['era'] for s in seasons),
            final_B=mean(r['seasons'][-1]['means']['B'] for r in worlds),
            final_P=mean(r['seasons'][-1]['means']['P'] for r in worlds),
            per_seed={str(seed):dict(worlds=len(a),over100=sum(r.get('lifetime_tail',{}).get('100',0) for r in a),observed=sum(r.get('lifetime_n',0) for r in a)) for seed in sorted({r['seed'] for r in worlds}) if (a:=[r for r in worlds if r['seed']==seed])},
            caveats=['role worlds within a seed are dependent; no player-level significance test','lifetime means observed window only','engine preview counters may repeat; check provenance','OPS/ERA are unweighted season means; not pooled rates','not a substitute for paired individual career, save/replay, or causal tests'])
    return result

def self_test():
    r=dict(seed=1,role='B',balance='coherent',counters=dict(requested=10,primary=7,unused=3),lifetime_n=100,lifetime_tail={'90':5,'100':1,'110':0,'120':0},lifetime_max=105,seasons=[dict(means={'B':50,'P':51},league={'ops':.7,'era':3.5})])
    a=audit([r])['coherent'];assert a['unused_fraction']==.3 and a['over100_fraction']==.01
    for rows in ([r,r],[dict(r,counters=dict(requested=10,primary=8,unused=3))]):
        try:audit(rows)
        except ValueError:pass
        else:raise AssertionError('invalid data accepted')
if __name__=='__main__':
    self_test()
    if len(sys.argv)>1:print(json.dumps(audit(list(read(sys.argv[1:]))),indent=2))
    else:print('self-test passed')
