"""L1 controlled ability curves by existing growth timing and game role."""
import argparse
from collections import defaultdict
from copy import deepcopy
from json import dumps
from pathlib import Path
from random import Random
from statistics import mean
from unittest.mock import patch

from development_depth import practice
from player_store import Player
from roster import make
from traits import PEAK, develop, initialize_traits
from update6_model import initialize


def groups(count):
    result=defaultdict(list)
    for pid in range(1,80001):
        role='P' if pid%2 else 'B'
        rng=Random(92000+pid)
        a=make(rng,pid,'C')
        a.update(age=18,world_seed=92000,foundation_policy=1,match_model=2)
        initialize_traits(a,rng)
        if a['traits']['potential']!='normal':
            continue
        key=role,a['traits']['timing']
        if len(result[key])<count:
            result[key].append(Player(pid,role,a,0,'farm'))
        if len(result)==10 and all(len(values)==count for values in result.values()):
            return result
    raise ValueError('not enough generated cohorts')


def measure(count):
    output=[]
    for (role,timing),players in sorted(groups(count).items()):
        assert timing in PEAK
        for policy in ('legacy','G','depth-normal'):
            points=defaultdict(list)
            for start in players:
                p=deepcopy(start)
                if policy!='legacy':
                    initialize(p.ability)
                points[18].append(mean(p.ability['skill']))
                for year in range(2027,2047):
                    if policy=='depth-normal':
                        for day in range(143):
                            # Hold fatigue at zero to isolate growth schedule and available headroom.
                            p.fatigue=0.
                            practice(p,0,'normal',(year-2027)*365+day,143)
                    develop(p,Random(f'timing:{p.id}:{year}'),year)
                    points[p.ability['age']].append(mean(p.ability['skill']))
            output.append(dict(role=role,timing=timing,policy=policy,count=count,
                curve=[dict(age=age,mean=mean(values),p10=sorted(values)[(count-1)//10],
                            p90=sorted(values)[9*(count-1)//10]) for age,values in points.items()]))
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count',type=int,default=40)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    with patch('traits.EVENTS',{}),patch('awakening.awaken',return_value=None):
        results=measure(args.count)
    args.output.write_text(dumps(results,indent=2)+'\n')
