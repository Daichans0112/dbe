"""Research-only controlled r12m latent ratings and combined-trait probes."""
import argparse
from copy import deepcopy
from json import dumps
from pathlib import Path
from random import Random
from statistics import mean
from unittest.mock import patch

from mentoring import session
from needs import train
from player_store import Player
from positioning import initialize
from roster import make
from technology import research, transmit
from training import daily
from traits import develop, initialize_traits


def player(role, pid, age=20):
    rng = Random(9140+pid)
    a = make(rng,pid,'SS')
    a.update(age=age,world_seed=3721,foundation_policy=1,match_model=2,iq=0.,aggr=0.)
    initialize(a)
    initialize_traits(a,rng)
    a['traits'] = {axis:'normal' for axis in a['traits']}
    a.update(skill=[65.]*3,talent=[85.]*3,peak=29,latent=dict(learning=50.,adaptation=50.,innovation=50.))
    return Player(pid,role,a,0,'farm')


def one_cell(role, axis, level, trials, seed, legendary):
    prepared = player(role,1)
    mentor = player(role,2)
    mentor.ability['skill'] = [90.]*3
    mentor.ability['technologies'] = [dict(id='audit:mentor',name='監査用の既存技術',skill=0,power=1.,difficulty=1.)]
    if legendary:
        prepared.ability['skill'] = [91.]*3
        prepared.ability['talent'] = [98.]*3
        prepared.ability['latent'].update(adaptation=70.,innovation=80.)
        mentor.ability['skill'] = [97.]*3
    prepared.ability['latent'][axis] = level
    probe = deepcopy(prepared)
    before = probe.ability['skill'][0]
    daily(probe,'contact' if role=='B' else 'strikeout',0,143)
    gain = probe.ability['skill'][0]-before
    conversion = []
    if role=='B':
        probe=deepcopy(prepared)
        conversion=train([probe],2027)
    inventions = legendary_inventions = transmissions = 0
    mentor_gains=[]
    for offset in range(trials):
        # Same independent RNG seeds/identity in each counterfactual cell.
        key=seed+offset
        result=research(deepcopy(prepared),0,key)
        inventions+=result is not None
        legendary_inventions+=bool(result and result.get('legendary'))
        transmissions+=transmit(deepcopy(prepared),mentor,0,key) is not None
        probe=deepcopy(prepared)
        session(probe,mentor,0,key)
        mentor_gains.append(probe.ability['skill'][0]-before)
    return dict(role=role,axis=axis,level=level,trials=trials,practice_gain=gain,
                inventions=inventions,legendary_inventions=legendary_inventions,
                transmissions=transmissions,mentor_gain=mean(mentor_gains),conversion=conversion)


def stacked(role, seed):
    output=[]
    archetypes={
        'reference':{}, 'growth_body_favorable':dict(learning='learner',longevity='long_peak',body='iron'),
        'growth_body_adverse':dict(learning='stagnant',longevity='short_peak',body='glass'),
        'late_mixed':dict(timing='late',learning='stagnant',longevity='long_peak',body='iron'),
    }
    with patch('traits.EVENTS',{}),patch('awakening.awaken',return_value=None):
        for name, traits in archetypes.items():
            p=player(role,1,age=20)
            p.ability.update(skill=[35.]*3, talent=[76.]*3)
            p.ability['traits'].update(traits)
            if traits.get('timing')=='late':
                p.ability['peak']=34
            curve=[dict(age=20,ability=35.)]
            for year in range(2027,2047):
                develop(p,Random(f'ability-stack:{seed}:{role}:{year}'),year)
                curve.append(dict(age=p.ability['age'],ability=mean(p.ability['skill'])))
            output.append(dict(role=role,traits=traits,profile=name,curve=curve))
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--values',type=int,nargs='+',default=(30,50,70,90))
    parser.add_argument('--trials',type=int,default=2000)
    parser.add_argument('--seed',type=int,default=55141)
    parser.add_argument('--legendary',action='store_true',help='hold base skills at 91 to expose the legendary latent thresholds')
    parser.add_argument('--revision',default='3b2048c')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.trials<1 or not all(0<=x<=100 for x in args.values):
        parser.error('trials must be positive and latent ratings within 0..100')
    cells=[one_cell(role,axis,value,args.trials,args.seed,args.legendary)
           for role in ('B','P') for axis in ('learning','adaptation','innovation') for value in args.values]
    out=dict(revision=args.revision,kind='controlled production functions',seed=args.seed,legendary_fixture=args.legendary,
             cells=cells,stacks=[x for role in ('B','P') for x in stacked(role,args.seed)])
    args.output.write_text(dumps(out,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()
