"""Pure opening roster and annual replacement recruit tail audit.
Actual deployed generators; no simulated career or scouting selection."""
import json,tempfile,sys,random,statistics as st
from pathlib import Path
from collections import Counter,defaultdict
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():(Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from integrated import run as world
  from player_store import Store,Player
  from career import fill_rookie
  rows=defaultdict(list)
  for seed in range(1000,1200):
   d=world(seed,teams=12,stop_day=0,world_seed=seed,foundation_policy=1,match_model=2,update6_model=1)
   assert d['day']==0
   assert all(not p['records'] for p in d['players'])
   for p in d['players']:
    a=p['ability']
    if a['profile']['entry_route']=='不明':continue
    rows['opening',p['role']].append(a)
   store=Store(Player(**p) for p in d['players'])
   r=random.Random(seed+9000)
   for role in ('B','P'):
    for club in range(12):
     p=fill_rookie(store,r,[],2027,club,'farm',role,seed,2,foundation_policy=1,match_model=2,update6_model=1)
     rows['replacement',role].append(p.ability)
  result=[]
  for (kind,role),aa in rows.items():
   def summary(xs):
    return dict(n=len(xs),mean_skill=st.mean(st.mean(a['skill']) for a in xs) if xs else None,mean_talent=st.mean(st.mean(a['talent']) for a in xs) if xs else None,high_talent=sum(st.mean(a['talent'])>=65 for a in xs),max_talent70=sum(max(a['talent'])>=70 for a in xs),body65=sum(max(a[k] for k in ('stamina','recovery','quick') if k in a)>=65 for a in xs))
   result.append(dict(kind=kind,role=role,all=summary(aa),zero_counts=dict(Counter(sum(x<.5 for x in a['skill']) for a in aa)),under10=summary([a for a in aa if st.mean(a['skill'])<10]),two_zero=summary([a for a in aa if sum(x<.5 for x in a['skill'])>=2]),routes={route:summary([a for a in aa if a['profile']['entry_route']==route]) for route in sorted(set(a['profile']['entry_route'] for a in aa))}))
  print(json.dumps(dict(test='PASS',rows=result),indent=2,ensure_ascii=False))
if __name__=='__main__':run()
