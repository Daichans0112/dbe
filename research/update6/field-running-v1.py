"""Controlled fielding and baserunning archetypes using pinned DBE match model2.
Synthetic ratings, team-wide intervention, no product modification."""
import sys,tempfile,json,random,copy,contextlib,io
from pathlib import Path
from collections import Counter
# speed, first step, judgment, catching, throwing, steal technique
PROFILES={'neutral':(50,50,50,50,50,50),'range':(65,85,75,25,25,25),'hands':(35,35,35,95,75,25),'runner':(90,40,55,30,30,55),'steal':(55,40,55,30,30,90)}
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   if k=='match.py':
    anchor="   t['catching']=[defensive_rating"
    assert v.count(anchor)==1
    v=v.replace(anchor,"   if 'research_steal' in club['B'][0]:\n    t['iq']=[(p['research_steal']-50)/15 for p in club['B']]\n"+anchor)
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
    assert sum(v)==300
    roster=copy.deepcopy(clubs)
    speed,step,judge,catch,arm,steal=v
    for p in roster[0]['B']:p.update(speed=speed,field=.2*speed+.45*step+.35*judge,catching=catch,arm=arm,research_steal=steal)
    with contextlib.redirect_stdout(io.StringIO()):result=match.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=2)
    t=result['teams'][0];b=sum((Counter(x) for x in t['B']),Counter());p=sum((Counter(x) for x in t['P']),Counter())
    assert b['FCH']>0 and b['FXO']>0
    rows.append(dict(seed=seed,profile=name,W=t['W'],R=b['R'],RA=p['R'],O=p['O'],FCH=b['FCH'],FO=b['FO'],FXO=b['FXO'],FE=b['FE'],SB=b['SB'],CS=b['CS']))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
