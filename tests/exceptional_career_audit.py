"""Measure observed exceptional ratings in controlled, uninterrupted careers."""
import argparse
from collections import Counter
import json
from random import Random

from player_store import Player
from roster import make
from technology import effective, research
from traits import develop, initialize_traits


def sample(trials, seed):
    pools=Counter()
    for index in range(trials):
        rng=Random(f'DBE-exceptional-audit:{seed}:{index}')
        role='B' if index%2 else 'P'
        a=make(rng,index+1,'1B')
        a.update(age=18,foundation_policy=1,awakening_policy=2,world_seed=seed)
        initialize_traits(a,rng)
        p=Player(index+1,role,a,0,'first')
        seen=set()
        for season in range(20):
            events=develop(p,rng,2027+season,world_seed=seed)
            if any(e['event']=='awakening' for e in events):
                seen.add('awakened')
            if max(a['skill'])>100:
                seen.add('raw_over_100')
            if max(effective(a))>100:
                seen.add('effective_over_100')
            for day in range(0,143,7):
                if (p.id+day//7)%13:
                    continue
                research(p,season*365+day,seed)
                if max(a['skill'])<=100<max(effective(a)):
                    seen.add('technique_crossing')
                    seen.add('effective_over_100')
        pools.update(seen)
    return dict(seed=seed,trials=trials,years=20,counts=pools)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trials',type=int,default=10000)
    parser.add_argument('--seed',type=int,default=509)
    args=parser.parse_args()
    print(json.dumps(sample(args.trials,args.seed),indent=2))
