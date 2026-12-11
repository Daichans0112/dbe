"""Bounded pitching coefficient calibration on actual season engine. No production edits."""
import sys,tempfile,json,random,copy,contextlib,io,statistics as st
from pathlib import Path
from collections import Counter
PROFILES={'neutral':(50,50,50),'strikeout_plus':(60,50,50),'suppression_plus':(50,60,50),'control_plus':(50,50,60),'strikeout_minus':(40,50,50),'suppression_minus':(50,40,50),'control_minus':(50,50,40)}
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from roster import make,POSITIONS
  from league_config import LeagueConfig
  import match
  import inspect,types
  source=inspect.getsource(match)
  models={}
  for label,control,k,hhr,hhit in [('current',.55,.28,.25,.12),('moderate',.45,.40,.32,.18),('strong',.35,.52,.40,.24)]:
   candidate=source
   for old,new in [('(.45,.55,.75,.18)',f'(.45,{control},.75,.18)'),('+.28*k',f'+{k}*k'),('-.25*h',f'-{hhr}*h'),('-.12*h',f'-{hhit}*h')]:
    assert candidate.count(old)==1,(old,candidate.count(old))
    candidate=candidate.replace(old,new)
   mod=types.ModuleType('research_'+label);exec(compile(candidate,'<research-match>','exec'),mod.__dict__);models[label]=mod
  rows=[]
  for seed in (540,541,542,543,544,545,546,547):
   rng=random.Random(seed)
   clubs=[{role:[make(rng,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for players in club.values():
     for p in players:p.update(foundation_policy=1,skill=[50]*3,technologies=[])
   for model,engine in models.items():
    for name,v in PROFILES.items():
     roster=copy.deepcopy(clubs)
     roster[0]['P'][0]['skill']=list(v)
     with contextlib.redirect_stdout(io.StringIO()):result=engine.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=2)
     t=result['teams'][0];p=t['P'][0];outs=p.get('O',0)
     assert outs>0
     allp=[x for team in result['teams'] for x in team['P']]
     rows.append(dict(seed=seed,model=model,league_outs=sum(x.get('O',0) for x in allp),league_R=sum(x.get('R',0) for x in allp),league_K=sum(x.get('K',0) for x in allp),league_BB=sum(x.get('BB',0) for x in allp),league_HR=sum(x.get('HR',0) for x in allp),profile=name,W=t['W'],outs=outs,K=p.get('K',0),BB=p.get('BB',0),HR=p.get('HR',0),R=p.get('R',0),ER=p.get('ER',0),RA9=27*p.get('R',0)/outs,K9=27*p.get('K',0)/outs,BB9=27*p.get('BB',0)/outs,HR9=27*p.get('HR',0)/outs))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
