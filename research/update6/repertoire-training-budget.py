"""Controlled shared training budget vs actual DBE daily training and annual growth.
Not a natural career; no injuries/retirement/selection during development."""
import json,sys,tempfile,random,contextlib,io
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import importlib.util
def load(n,f):
 s=importlib.util.spec_from_file_location(n,Path(__file__).with_name(f));m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
base=load('base','repertoire-match-integration.py')
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from roster import make,POSITIONS
  from league_config import LeagueConfig
  import match,training,traits,awakening
  from health import recovery_rate
  original=match.ratings
  # Isolate ordinary development: no annual random events or awakening.
  oldevents=traits.EVENTS;oldawake=awakening.awaken
  traits.EVENTS={};awakening.awaken=lambda *a,**k:None
  rows=[]
  try:
   for seed in (509,510,511):
    r=random.Random(seed)
    clubs=[{role:[make(r,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
    for club in clubs:
     for role,players in club.items():
      for a in players:a.update(foundation_policy=1,skill=[50]*3,technologies=[])
    import copy
    starts=[]
    for i,a in enumerate(clubs[0]['P']):
     a=copy.deepcopy(a);a.update(age=19,talent=[78,78,78],peak=28)
     traits.initialize_traits(a,random.Random(seed*100+i))
     # Hold core starting ratings and talent equal across all plans.
     a.update(age=19,peak=28,skill=[50.]*3,talent=[78.]*3)
     starts.append(a)
    for plan in ('balanced','strikeout','suppression','control','focus','expand'):
     roster=copy.deepcopy(clubs);deltas=[];skill=[]
     for i,a in enumerate(starts):
      p=SimpleNamespace(id=a['id'],role='P',league='first',ability=copy.deepcopy(a),fatigue=0.,injured_until=0,rest_until=0,form=0)
      for y in range(8):
       for day in range(143):
        p.fatigue=max(0,p.fatigue-recovery_rate('P',p.ability['dur'],(p.ability['recovery']-50)/15))
        if plan in ('strikeout','suppression','control'):training.daily(p,plan,day,143)
       traits.develop(p,random.Random(seed*10000+i*100+y),2027+y)
      roster[0]['P'][i]=p.ability;skill.append(p.ability['skill'])
      pid=seed*100+i
      a0=base.metrics(base.dev.gen(pid));a1=base.metrics(base.dev.career(pid,plan)) if plan in ('focus','expand') else a0
      deltas.append(tuple(y-x for x,y in zip(a0,a1)))
     calls=[0]
     def patched(values,role,policy):
      v=original(values,role,policy)
      if role=='P':
       j=calls[0];calls[0]+=1
       if j<13:return tuple(x+y for x,y in zip(v,deltas[j]))
      return v
     match.ratings=patched
     try:
      with contextlib.redirect_stdout(io.StringIO()):result=match.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=0)
     finally:match.ratings=original
     assert calls[0]==52
     t=result['teams'][0];p=sum((Counter(x) for x in t['P']),Counter());pa=sum(p[k] for k in ('BB','K','HR','1B','2B','3B','OUT','DP','SF','ROE'))
     rows.append(dict(seed=seed,plan=plan,W=t['W'],R=p['R'],O=p['O'],K=p['K'],BB=p['BB'],HR=p['HR'],PA=pa,skill=[round(sum(s[j] for s in skill)/13,3) for j in range(3)],delta=[round(sum(d[j] for d in deltas)/13,4) for j in range(3)]))
  finally:traits.EVENTS=oldevents;awakening.awaken=oldawake
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
