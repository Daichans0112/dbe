"""Experimental probability policy only; no production or save changes."""
from math import prod

def bonus_c(practice_days, season_days):
    if season_days <= 0 or practice_days < 0:
        raise ValueError('invalid practice exposure')
    return .05 * min(1., practice_days / season_days)

def bonus_d(misses):
    if misses < 0:
        raise ValueError('negative misses')
    return .01 * min(5, max(0, (misses-2)//3))

def probability(policy, practice_days, season_days, misses):
    if policy not in ('base','C','D','CD'):
        raise ValueError('unknown policy')
    return min(.20, .10 + (bonus_c(practice_days,season_days) if 'C' in policy else 0)
                        + (bonus_d(misses) if 'D' in policy else 0))

def cumulative(policy, draws, practice_fraction):
    return 1-prod(1-probability(policy,practice_fraction,1,i) for i in range(draws))

if __name__ == '__main__':
    import json
    assert [round(bonus_d(i),2) for i in (0,4,5,7,8,10,11,13,14,16,17,30)] == [0,0,.01,.01,.02,.02,.03,.03,.04,.04,.05,.05]
    assert bonus_c(0,143)==0 and bonus_c(200,143)==.05
    assert abs(probability('CD',143,143,17)-.20)<1e-12
    assert abs(cumulative('base',20,0)-(1-.9**20))<1e-12
    print(json.dumps([dict(policy=p,practice_fraction=f,draws=n,probability=round(cumulative(p,n,f),6))
        for p in ('base','C','D','CD') for f in (0,.3,.6,1) for n in (5,10,20)],indent=2))
