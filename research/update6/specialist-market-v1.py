"""Equal core-sum specialist market audit using actual PA simulation.
No product edits. Synthetic club-wide stress test; not causal individual WAR."""
import sys,tempfile,json,random,copy,contextlib,io,statistics as st
from pathlib import Path
from collections import Counter
PROFILES={'neutral':(50,50,50),'contact':(80,35,35),'power':(35,80,35),'onbase':(35,35,80)}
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
  rows=[]
  for seed in (515,516,517,518,519):
   rng=random.Random(seed)
   clubs=[{role:[make(rng,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for players in club.values():
     for p in players:p.update(foundation_policy=1,skill=[50]*3,technologies=[],age=23,ability_history=[])
   for name,v in PROFILES.items():
    assert sum(v)==150
    roster=copy.deepcopy(clubs)
    for p in roster[0]['B']:p['skill']=list(v)
    with contextlib.redirect_stdout(io.StringIO()):result=match.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=2)
    t=result['teams'][0];b=sum((Counter(x) for x in t['B']),Counter())
    # Actual batting runs estimator, not total WAR (defense omitted).
    all_rows=[x for team in result['teams'] for x in team['B']]
    base=sum(runs(x) for x in all_rows)/max(1,sum(batting(x)[2] for x in all_rows))
    observations=[]
    for a,stat in zip(roster[0]['B'],t['B']):
     p=Player(a['id'],'B',a,0,'farm')
     before=projected(p,2027,143,{},70,seed,0,1,.42,workload_evidence=True)
     pa=batting(stat)[2]
     if pa:
      bw=(runs(stat)-base*pa)/10
      p.records={'2027:first':dict(stat)}
      after=projected(p,2027,143,{(2027,p.id):bw},70,seed,0,1,.42,workload_evidence=True)
      observations.append(dict(id=p.id,pa=pa,batting_value=bw,pre=before[0],post=after[0]))
    rows.append(dict(seed=seed,profile=name,ratings=v,W=t['W'],R=b['R'],PA=batting(b)[2],HR=b['HR'],BB=b['BB'],K=b['K'],players=observations,pre=st.mean(x['pre'] for x in observations),post=st.mean(x['post'] for x in observations),batting_value=sum(x['batting_value'] for x in observations)))
   group=rows[-4:]
   common=set.intersection(*(set(x['id'] for x in row['players']) for row in group))
   assert common
   for i in common:
    assert len({next(x['pre'] for x in row['players'] if x['id']==i) for row in group})==1
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
