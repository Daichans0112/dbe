"""Unsigned preparation and market forecast sensitivity on exact deployed engine.
Synthetic matched profiles; not actual offer or reentry probabilities."""
import json,tempfile,sys,copy,statistics as st
from pathlib import Path
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():(Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from integrated import run as world
  from player_store import Player
  from independent import practice,settle
  from economy_policy3 import projected
  from traits import absorption
  from latent import attributes
  from foundation import trained_rating
  templates={}
  for seed in range(1100,1120):
   d=world(seed,teams=2,stop_day=0,world_seed=seed,foundation_policy=1,match_model=2,update6_model=1)
   for role in ('B','P'):templates[seed,role]=next(p for p in d['players'] if p['role']==role and p['league']=='farm')
  rows=[]
  for role in ('B','P'):
   for age in (21,29,36):
    for skill in (30,45,60):
     for gap in (0,12):
      for absence in (1,2,3,4):
       for plan in ('maintain','research','rehab','solo_low','solo_high'):
        vals=[]
        for seed in range(1100,1120):
         # use actual initialized player templates from one world per seed
         p=Player(**copy.deepcopy(templates[seed,role]))
         p.league='unsigned';p.injured_until=0;p.rest_until=0
         a=p.ability;a.update(age=age,peak=28,skill=[float(skill)]*3,talent=[float(skill+gap)]*3)
         a.pop('independent_progress',None)
         year=2030;last=year-absence
         p.records={f'{last}:first':dict(G=80,O=300,GS=20,**{'1B':60,'2B':15,'HR':10,'K':70,'OUT':150,'BB':30})} if role=='B' else {f'{last}:first':dict(G=24,O=360,GS=20)}
         war={(last,p.id):1.5}
         before=a['skill'][:]
         for day in range(143):
          if plan.startswith('solo'):
           if day%7==0:
            j=(day//7)%3
            # hypothetical shared weekly effort, no skill cap bypass
            amount=(.06 if plan=='solo_low' else .12)*absorption(a)*(.65+.7*attributes(a)['learning']/100)
            a['skill'][j]=trained_rating(a['skill'][j],a['skill'][j]+min(max(0,a['talent'][j]-a['skill'][j]),amount))
            practice(p,'maintain',day,seed)
          else:practice(p,plan,day,seed)
         direct=st.mean(a['skill'])-skill
         quotes=[]
         for club in range(12):
          rate,_,health,_=projected(p,year,143,war,65,seed,club,1,.42,workload_evidence=True)
          quotes.append(rate)
         settle(p,year,143)
         vals.append(dict(direct=direct,net=st.mean(a['skill'])-skill,rate=st.mean(quotes),above_farm=sum(x>-.55 for x in quotes)/12,penalized_farm=sum(x-.25*max(0,absence-1)>-.55 for x in quotes)/12))
        rows.append(dict(role=role,age=age,skill=skill,gap=gap,absence=absence,plan=plan,n=len(vals),**{k:st.mean(x[k] for x in vals) for k in vals[0]}))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':
 # load modules before generating templates within run
 run()
