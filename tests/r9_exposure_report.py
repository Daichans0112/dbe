"""Summarize 48376028166 without repeating careers or simulating games."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random

YEARS = (5, 10, 20)
# Exact ordered timing axis and seed formula from this workflow's engine.
TIMING = ('ultra_early', 'early', 'normal', 'late', 'ultra_late')
WEIGHTS = (1, 6, 86, 6, 1)

def classify(row):
    return Random(row['seed'] * 100000 + row['player_id']).choices(TIMING, WEIGHTS)[0]

def summarize(rows):
    by_year = {}
    for year in YEARS:
        active = [r for r in rows if r['exit_year'] is None or r['exit_year'] > year]
        seen = lambda r: any(y <= year for y in r['outcomes'].values())
        labels = Counter(k for r in rows for k,y in r['outcomes'].items() if y <= year)
        active_labels = Counter(k for r in active for k,y in r['outcomes'].items() if y <= year)
        events = [x for r in rows for x in r['annual'] if x['year'] <= year and x['eligible_at_draw']]
        by_year[year] = dict(entrants=len(rows), encounters=sum(map(seen,rows)),
            active=len(active), active_encounters=sum(map(seen,active)), retired=len(rows)-len(active),
            retired_without_encounter=sum(r['exit_year'] is not None and r['exit_year'] <= year and not seen(r) for r in rows),
            ever_eligible=sum(any(x['year']<=year and x['eligible_at_draw'] for x in r['annual']) for r in rows),
            eligible_draws=len(events), distinct_keys=len({x['awakening_key'] for x in events}),
            subtypes=labels, active_subtypes=active_labels)
    return dict(by_year=by_year, early_retired=sum(r['exit_year'] is not None and r['exit_year']<=3 for r in rows))

def report(folder):
    worlds={}
    for p in sorted(folder.glob('exposure-*.json')):
        data=json.loads(p.read_text()); cfg=data['config']
        assert (cfg['teams'],cfg['games'],cfg['plan'],cfg['years']) == (12,[143,120],'balanced',20)
        key=cfg['seeds'][0], cfg['role']
        assert key not in worlds and len(data['careers'])==24
        for row in data['careers']:
            assert row['seed']==key[0]
            row['entry_timing']=classify(row)
        worlds[key]=data['careers']
    assert set(worlds)=={(seed,role) for seed in range(3201,3213) for role in 'BP'}
    focus,both_npc,entrants=[],[],[]
    divergent=0
    for seed in range(3201,3213):
        b,p=worlds[seed,'B'],worlds[seed,'P']
        focused=[r for rows in (b,p) for r in rows if r['focus']]
        assert len(focused)==2 and {r['role'] for r in focused}==set('BP')
        focus.extend(focused)
        excluded={r['player_id'] for r in focused}
        canonical=b if seed%2==0 else p
        both_npc.extend(r for r in canonical if r['player_id'] not in excluded)
        entrants.extend(canonical)
        lookup={r['player_id']:r for r in p}
        divergent+=sum((r['outcomes'],r['exit_year'])!=(lookup[r['player_id']]['outcomes'],lookup[r['player_id']]['exit_year'])
                       for r in b if r['player_id'] not in excluded)
    groups={}
    for name,rows in (('focus',focus),('NPC_without_either_focus',both_npc),('all_entrants_one_world_per_seed',entrants)):
        for label,select in (('all',lambda r:True),('B',lambda r:r['role']=='B'),('P',lambda r:r['role']=='P'),
                             ('late',lambda r:r['entry_timing'] in ('late','ultra_late')),
                             ('late_B',lambda r:r['role']=='B' and r['entry_timing'] in ('late','ultra_late')),
                             ('late_P',lambda r:r['role']=='P' and r['entry_timing'] in ('late','ultra_late'))):
            groups[f'{name}:{label}']=summarize([r for r in rows if select(r)])
    return dict(groups=groups, divergent_duplicate_npcs=divergent,
                focus=[{k:r[k] for k in ('seed','role','exit_year','entry_timing','outcomes')} for r in focus])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(report(parser.parse_args().folder),ensure_ascii=False,indent=2))
