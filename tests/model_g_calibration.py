"""Estimate provisional model G PA baseline offsets from fixed rosters."""
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from math import log
from statistics import mean

from awards import batting
from browser_bridge import Bridge,current_players
from match import season


def rates(seed, version):
    bridge=Bridge()
    bridge.step(dict(op='new',seed=seed))
    roster=[{role:[p['ability'] for p in current_players(bridge.state)
                   if p['club']==club and p['league']=='first' and p['role']==role]
             for role in ('B','P')} for club in range(12)]
    result=season(seed=seed,roster=roster,match_model=version)
    row=Counter()
    for club in result['teams']:
        for p in club['B']:row.update(p)
    hits,_,pa=batting(row)
    bb,k,hr=[row[key] for key in ('BB','K','HR')]
    return [bb/pa,k/(pa-bb),hr/(pa-bb-k),(hits-hr)/(pa-bb-k-hr)]


def calibration():
    seeds=(509,510)
    with redirect_stdout(io.StringIO()):
        rows={str(v):[rates(seed,v) for seed in seeds] for v in (0,1)}
    def logit(p):
        return log(p/(1-p))
    offsets=[logit(mean(a))-logit(mean(b)) for a,b in zip(zip(*rows['0']),zip(*rows['1']))]
    return dict(seeds=seeds,rates=rows,log_odds_offsets=offsets)


if __name__=='__main__':
    print(json.dumps(calibration(),indent=2))
