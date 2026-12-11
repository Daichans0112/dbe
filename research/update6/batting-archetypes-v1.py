"""Actual pinned DBE match engine: equal-budget batting archetypes.
Detailed ratings are synthetic; mapping is provisional, not a pitch-level simulator."""
import sys,tempfile,json,random,copy,contextlib,io
from pathlib import Path
from collections import Counter
# bat control, bat speed, launch skill, discipline, pitch recognition
PROFILES={'neutral':(50,50,50,50,50),'contact':(85,35,30,45,55),'power':(35,85,75,30,25),'onbase':(55,30,30,85,50)}
def mapping(v):
 b,s,l,d,r=v
 return (.75*b+.25*r,.65*s+.35*l,.8*d+.2*r)
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from roster import make,POSITIONS
  from league_config import LeagueConfig
  import match
  rows=[]
  for seed in (509,510,511):
   rng=random.Random(seed)
   clubs=[{role:[make(rng,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for players in club.values():
     for p in players:p.update(foundation_policy=1,skill=[50]*3,technologies=[])
   for name,v in PROFILES.items():
    assert sum(v)==250
    roster=copy.deepcopy(clubs)
    for p in roster[0]['B']:p['skill']=list(mapping(v))
    with contextlib.redirect_stdout(io.StringIO()):result=match.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=2)
    t=result['teams'][0];b=sum((Counter(x) for x in t['B']),Counter())
    h=sum(b[k] for k in ('1B','2B','3B','HR'));ab=h+sum(b[k] for k in ('K','OUT','DP','ROE'));pa=ab+b['BB']+b['SF'];tb=sum(i*b[k] for i,k in enumerate(('1B','2B','3B','HR'),1))
    assert pa>0 and ab>0
    rows.append(dict(seed=seed,profile=name,ratings=mapping(v),W=t['W'],H=h,AB=ab,PA=pa,TB=tb,BB=b['BB'],K=b['K'],HR=b['HR'],SF=b['SF'],R=b['R']))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
