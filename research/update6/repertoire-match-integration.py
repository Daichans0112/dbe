"""Actual pinned DBE match engine, synthetic controlled team experiment.
Uses ratings-space changes from a fixed repertoire baseline, NOT final integration."""
import json,sys,random,contextlib,io,importlib.util,hashlib
from pathlib import Path
from collections import Counter
def load(name,file):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
dev=load('dev','repertoire-development-v1.py')
rep=load('rep','repertoire-prototype.py')
def metrics(p):
 family={x:k for k,v in dev.FAMILIES.items() for x in v}
 shapes={'fastball':(153,0,15),'slider':(137,-18,-5),'curve':(118,-12,-22),'fork':(143,2,-20),'change':(130,12,-8),'run':(145,18,-5),'special':(105,0,-10)}
 weights={k:max(1,v[1]-25)*v[2] for k,v in p.items()}
 total=sum(weights.values())
 ps=[rep.Pitch(k,*shapes[family[k]],q,q,50,m/100,weights[k]/total) for k,(cap,q,m) in p.items()]
 return rep.metrics(ps,65)[:3]
def run():
 raw=Path('pinned/engine_bundle.json').read_bytes()
 import tempfile
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(raw).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from roster import make,POSITIONS
  from league_config import LeagueConfig
  import match
  original=match.ratings
  rows=[]
  for seed in (509,510,511):
   r=random.Random(seed)
   clubs=[{role:[make(r,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for role,players in club.items():
     for p in players:p.update(foundation_policy=1,skill=[50]*3,technologies=[])
   for plan in ('baseline','zero','focus','expand'):
    # Intercept ratings for the first 13 pitcher calls only; match.season
    # constructs roster arrays once. No mutation of roster or product source.
    calls=[0]
    deltas=[]
    for i in range(13):
     pid=seed*100+i
     a=metrics(dev.gen(pid));b=metrics(dev.career(pid,plan)) if plan in ('focus','expand') else a
     deltas.append(tuple(y-x for x,y in zip(a,b)))
    def patched(values,role,policy):
     v=original(values,role,policy)
     if role=='P':
      j=calls[0];calls[0]+=1
      if j<13:return tuple(x+y for x,y in zip(v,deltas[j]))
     return v
    match.ratings=original if plan=='baseline' else patched
    try:
     with contextlib.redirect_stdout(io.StringIO()):
      result=match.season(seed,config=LeagueConfig(4,143),roster=clubs,match_model=0)
    finally:match.ratings=original
    if plan!='baseline':assert calls[0]==52
    team=result['teams'][0];p=sum((Counter(x) for x in team['P']),Counter())
    pa=sum(p[k] for k in ('BB','K','HR','1B','2B','3B','OUT','DP','SF','ROE'))
    rows.append(dict(seed=seed,plan=plan,W=team['W'],R=p['R'],O=p['O'],K=p['K'],BB=p['BB'],HR=p['HR'],PA=pa,league_runs=result['runs'],delta=[round(sum(d[j] for d in deltas)/13,4) for j in range(3)]))
    if plan=='zero':assert {k:v for k,v in rows[-1].items() if k!='plan'}=={k:v for k,v in rows[-2].items() if k!='plan'}
  print(json.dumps(dict(bundle_sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),rows=rows,test='PASS'),indent=2))
if __name__=='__main__':run()
