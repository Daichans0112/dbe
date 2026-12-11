import argparse
import contextlib, io, json, random

parser=argparse.ArgumentParser()
parser.add_argument('--match-model',type=int,choices=(0,1,2),default=0)
model=parser.parse_args().match_model
from collections import Counter
from awards import batting
from league_config import LeagueConfig
from match import season
from roster import make
from traits import initialize_traits

counts = dict(players=0,single_over_100=0,multi_over_100=0,axes_over_110=0,axes_over_120=0)
r = random.Random(509)
for i in range(100000):
    a=make(r,i,'C')
    a['foundation_policy']=1
    if model:a['match_model']=model
    initialize_traits(a,r)
    highs=sum(x>100 for x in a['talent'])
    counts['players']+=1
    counts['single_over_100']+= highs==1
    counts['multi_over_100']+= highs>=2
    counts['axes_over_110']+=sum(x>110 for x in a['talent'])
    counts['axes_over_120']+=sum(x>120 for x in a['talent'])
cases={}
for label, skills in {'100':[100,50,50],'115':[115,50,50],'power':[100,100,50],'discipline':[100,50,100],'ordinary':[50,50,50]}.items():
    observed=Counter()
    for seed in (509,510,511):
        r=random.Random(seed)
        clubs=[{role:[make(r,i,'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
        for t, club in enumerate(clubs):
            for role, players in club.items():
                for p in players:
                    p.update(foundation_policy=1,skill=list(skills) if t==0 and role=='B' else [50]*3)
        with contextlib.redirect_stdout(io.StringIO()):
            result=season(seed,config=LeagueConfig(4,143),roster=clubs,match_model=model)
        for row in result['teams'][0]['B']: observed.update(row)
    hits, ab, pa=batting(observed)
    cases[label]=dict(pa=pa,avg=hits/ab,hr_per_pa=observed['HR']/pa,bb_per_pa=observed['BB']/pa)
print(json.dumps(dict(talent=counts,batting=cases),indent=2))
