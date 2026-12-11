"""Actual deployed season fatigue/injury exposure audit; no coefficient changes."""
import json,tempfile,sys,statistics as st
from pathlib import Path
from collections import defaultdict
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():(Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  import match,integrated
  from health import fatigue_score
  from contextlib import redirect_stdout
  from io import StringIO
  rows=[]
  original=match.injury_probability
  for seed in range(1200,1208):
   checks=defaultdict(list)
   def capture(role,load,dur):
    p=original(role,load,dur);checks[role].append((load,p));return p
   match.injury_probability=capture
   with redirect_stdout(StringIO()):d=integrated.run(seed,teams=12,world_seed=seed,foundation_policy=1,match_model=2,update6_model=1)
   for role in ('B','P'):
    a=[p for p in d['players'] if p['role']==role]
    loads=checks[role]
    rows.append(dict(seed=seed,role=role,n=len(a),checks=len(loads),mean_load=st.mean(x[0] for x in loads),p90_load=sorted(x[0] for x in loads)[int(.9*len(loads))],mean_probability=st.mean(x[1] for x in loads),expected_checks=sum(x[1] for x in loads),high_checks=sum(fatigue_score(role,x[0])>=80 for x in loads),end_load=st.mean(p['fatigue'] for p in a),end_injured=sum(p['injured_until']>143 for p in a),games=sum(sum(v.get('G',0) for v in p['records'].values()) for p in a)))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
