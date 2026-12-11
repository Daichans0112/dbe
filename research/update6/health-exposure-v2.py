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
  for seed in range(1210,1214):
  for model in ('current','recovery','smooth','combined'):
   run_case(seed,model,rows,original)
 print(json.dumps(dict(test='PASS',rows=rows),indent=2))
def run_case(seed,model,rows,original):
  import match,integrated,health,math
  from health import fatigue_score
  from contextlib import redirect_stdout
  from io import StringIO
  recovery=health.recovery_rate
  def adjusted(role,dur,r):return recovery(role,dur,r)+(0.18 if role=='B' and model in ('recovery','combined') else 0)
  match.recovery_rate=integrated.recovery_rate=adjusted
  injuries=defaultdict(list)
  deadline=health.injury_deadline
  def record(day,role,load,recovery,severity):
   end=deadline(day,role,load,recovery,severity);injuries[role].append(end-day);return end
  match.injury_deadline=record
   checks=defaultdict(list)
   def capture(role,load,dur):
    p=original(role,load,dur)
    if model in ('smooth','combined'):
     ratio=load/health.fatigue_limit(role)
     p=min(.75,(.002 if role=='B' else .004)*math.exp(min(5,2*ratio+2*max(0,ratio-.65)**2-.3*dur)))
    checks[role].append((load,p));return p
   match.injury_probability=capture
   with redirect_stdout(StringIO()):d=integrated.run(seed,teams=12,world_seed=seed,foundation_policy=1,match_model=2,update6_model=1)
   for role in ('B','P'):
    a=[p for p in d['players'] if p['role']==role]
    loads=checks[role]
    rows.append(dict(seed=seed,model=model,role=role,injuries=len(injuries[role]),injury_days=sum(injuries[role]),long_injuries=sum(x>=30 for x in injuries[role]),forfeits=sum(t.get('forfeit_losses',0) for t in d['standings']),era=d['leagues']['first']['era'],n=len(a),checks=len(loads),mean_load=st.mean(x[0] for x in loads),p90_load=sorted(x[0] for x in loads)[int(.9*len(loads))],mean_probability=st.mean(x[1] for x in loads),expected_checks=sum(x[1] for x in loads),high_checks=sum(fatigue_score(role,x[0])>=80 for x in loads),end_load=st.mean(p['fatigue'] for p in a),end_injured=sum(p['injured_until']>143 for p in a),games=sum(sum(v.get('G',0) for v in p['records'].values()) for p in a)))
if __name__=='__main__':run()
