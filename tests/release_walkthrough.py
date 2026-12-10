"""Checkpoint-level WT: independent bulk vs mixed save/reload progression."""
import json
from checkpoint import new,advance
from daily_checkpoint import advance_days
from player_store import Store,Player
from awakening_policy import version
from copy import deepcopy

for seed in (42,509,3201):
    for role in ('B','P'):
        s=advance_days(new(seed,2,(36,30)),1)
        focus=next(p['id'] for p in s['partial']['players'] if p['role']==role)
        s['focus']=focus
        for year in range(3):
            players=s.get('partial',{}).get('players',s['players'])
            p=next(p for p in players if p['id']==focus)
            if p['league']!='retired':
                s['season_training']={'id':focus,'plan':'analysis'}
            else:
                s.pop('season_training',None)
            bulk=advance_days(deepcopy(s),36)
            mixed=deepcopy(s)
            for n in (1,3,7,2,11,12):
                mixed=advance_days(json.loads(json.dumps(mixed)),n)
                if mixed['next_year']!=s['next_year']:break
            assert bulk==mixed,(seed,role,year)
            s=bulk
            assert version(s)==2
            assert len(s['history'])==year+1
            assert sum(p['league']!='retired' for p in s['players'])==104
            assert len({p['id'] for p in s['players']})==len(s['players'])
            for p in s['players']:
                a=p['ability']
                assert len(a.get('secret_awakenings',[]))<=1
                assert 0<=a.get('awakening_practice_days',0)<=36
                assert a.get('awakening_misses',0)>=0
        print('WT PASS',seed,role,len(s['history']),len(s['players']))
print('18 season paired walkthroughs passed')
