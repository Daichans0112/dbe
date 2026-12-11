"""Bounded batting eye coefficient sensitivity using actual PA simulation.
No product edits. One target batter in a neutral lineup, held-out seeds; batting proxy only."""
import sys,tempfile,json,random,copy,contextlib,io,statistics as st
from pathlib import Path
from collections import Counter
PROFILES={'neutral':(50,50,50),'contact_plus':(60,50,50),'power_plus':(50,60,50),'eye_plus':(50,50,60),'eye_specialist':(35,35,80),'contact_eye':(60,50,60)}
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from roster import make,POSITIONS
  from league_config import LeagueConfig
  from player_store import Player
  from economy_policy3 import projected
  from awards import batting
  def runs(s):return sum(s.get(k,0)*v for k,v in {'1B':.47,'2B':.78,'3B':1.09,'HR':1.4,'BB':.33,'SB':.2,'CS':-.4,'K':-.27,'OUT':-.27,'DP':-.54,'SF':-.1,'ROE':.25}.items())
  import match
  import inspect
  source=inspect.getsource(match)
  anchor='(.45,.55,.75,.18)'
  assert source.count(anchor)==1
  models={}
  for label,eye in [('current',.45),('eye55',.55),('eye65',.65)]:
   import types
   mod=types.ModuleType('match_research_'+label)
   exec(compile(source.replace(anchor,f'({eye},.55,.75,.18)'),'<research-match>','exec'),mod.__dict__)
   models[label]=mod
  rows=[]
  for seed in (540,541,542,543,544,545):
   rng=random.Random(seed)
   clubs=[{role:[make(rng,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for players in club.values():
     for p in players:p.update(foundation_policy=1,skill=[50]*3,technologies=[],age=23,ability_history=[])
   for model,engine in models.items():
    for name,v in PROFILES.items():
     assert len(v)==3
     roster=copy.deepcopy(clubs)
     roster[0]['B'][0]['skill']=list(v)
     with contextlib.redirect_stdout(io.StringIO()):result=engine.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=2)
     t=result['teams'][0];b=sum((Counter(x) for x in t['B']),Counter())
     # Actual batting runs estimator, not total WAR (defense omitted).
     all_rows=[x for team in result['teams'] for x in team['B']]
     base=sum(runs(x) for x in all_rows)/max(1,sum(batting(x)[2] for x in all_rows))
     observations=[]
     for a,stat in zip(roster[0]['B'][:1],t['B'][:1]):
      p=Player(a['id'],'B',a,0,'farm')
      before=projected(p,2027,143,{},70,seed,0,1,.42,workload_evidence=True)
      pa=batting(stat)[2]
      if pa:
       bw=(runs(stat)-base*pa)/10
       p.records={'2027:first':dict(stat)}
       after=projected(p,2027,143,{(2027,p.id):bw},70,seed,0,1,.42,workload_evidence=True)
       observations.append(dict(id=p.id,pa=pa,batting_value=bw,pre=before[0],post=after[0]))
     assert observations
     target=t['B'][0]; pa=batting(target)[2]
     rows.append(dict(seed=seed,model=model,profile=name,ratings=v,W=t['W'],R=b['R'],PA=pa,HR=target.get('HR',0),BB=target.get('BB',0),K=target.get('K',0),players=observations,pre=observations[0]['pre'],post=observations[0]['post'],batting_value=observations[0]['batting_value'],runs_per_600=600*runs(target)/pa,league_PA=sum(batting(x)[2] for x in all_rows),league_BB=sum(x.get('BB',0) for x in all_rows),league_HR=sum(x.get('HR',0) for x in all_rows)))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
