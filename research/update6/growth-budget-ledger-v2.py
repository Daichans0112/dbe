"""Candidate G focused budget connection, matched real training/annual/offseason calls. No matches. Research only."""
import json,tempfile,sys,random,statistics as st,copy
from pathlib import Path
from types import SimpleNamespace
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   if k=='traits.py':
    anchor=" physical_age=max(0,age-27)"
    assert v.count(anchor)==1
    v=v.replace(" credit=a.pop('training_credit',[0.,0.,0.])"," credit=a.pop('training_credit',[0.,0.,0.])\n research_before=a['skill'][:]")
    v=v.replace(anchor," if age<peak and a.get('research_mode')=='G_focus':\n  from research_budget import connect\n  connect(a,research_before,credit,year)\n a.pop('research_exposure',None)\n"+anchor)
   if k=='training.py':
    anchor=" j=PLANS[p.role][plan]\n # Redistribute"
    assert v.count(anchor)==1
    v=v.replace(anchor," j=PLANS[p.role][plan]\n if a.get('research_mode')=='G_focus' and a['age']<a['peak']:\n  exposure=a.setdefault('research_exposure',[0.,0.,0.]);exposure[j]+=eff/season_days/(1+max(0,p.fatigue)*.1)\n # Redistribute")
   (Path(tmp)/k).write_text(v)
  (Path(tmp)/'research_budget.py').write_text(HELPER)
  sys.path.insert(0,tmp)
  import traits,training,awakening
  from roster import make
  traits.EVENTS={};awakening.awaken=lambda *a,**kw:None
  rows=[]
  for role in ('B','P'):
   for age in (21,):
    for mode,plan,days in [(m,p,d) for m in ('current','G_focus') for p,d in [('balanced',0),('contact' if role=='B' else 'control',42),('contact' if role=='B' else 'control',143)]]:
     samples=[]
     for i in range(300):
      a=make(random.Random(800000+i),i+1,'C' if role=='B' else 'P')
      a.update(age=age,foundation_policy=1,match_model=2)
      traits.initialize_traits(a,random.Random(900000+i));a['peak']=28
      a['skill']=[50.,50.,50.];a['talent']=[70.,70.,70.];a['research_mode']=mode
      a['research_eff']=1.
      p=SimpleNamespace(id=a['id'],role=role,league='first',ability=a,fatigue=0.,injured_until=0,rest_until=0,form=0)
      j=0 if role=='B' else 2
      for d in range(days):
       p.fatigue=0 # controlled availability, not natural fatigue
       training.daily(p,plan,d,143)
      daily=a['skill'][:];credit=a.get('training_credit',[0.,0.,0.])[:]
      traits.develop(p,random.Random(1000000+i),2027)
      annual=a['skill'][:]
      training.apply(p,plan,2027)
      samples.append(dict(daily=daily[j]-50,credit=credit[j],annual=annual[j]-daily[j],offseason=a['skill'][j]-annual[j],net=a['skill'][j]-50,season_total=sum(annual)-150,final_total=sum(a['skill'])-150,other_mean=(sum(a['skill'])-a['skill'][j]-100)/2))
     rows.append(dict(role=role,age=age,mode=mode,plan=plan,days=days,n=len(samples),**{k:st.mean(x[k] for x in samples) for k in samples[0]}))
  # Validate budget-neutral allocation, including saturated target and partial exposure.
  for credit in ([0,0,0],[.4,0,0],[.2,.2,.2],[0,0,.8]):
   for rooms in ([20,20,20],[0,20,20],[0,0,0],[1,2,3]):
    weights=focus_weights(credit)
    out=allocate(6.5,weights,rooms)
    assert abs(sum(weights)-1)<1e-9
    assert sum(out)<=6.5+1e-9 and all(0<=x<=r+1e-9 for x,r in zip(out,rooms))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
def focus_weights(credit):
 # Existing prepeak credit is realized skill, not raw session count.
 # Provisional mapping for sensitivity only, not a production policy.
 total=sum(max(0,x) for x in credit)
 strength=min(1,total/.5)
 return [(1-strength)/3+strength*(.14+.58*max(0,x)/total) if total else 1/3 for x in credit]
def allocate(budget,weights,rooms):
 out=[0.]*3
 for _ in range(3):
  active=[j for j in range(3) if rooms[j]-out[j]>1e-9]
  remaining=budget-sum(out)
  if not active or remaining<=1e-9:break
  w=sum(weights[j] for j in active)
  for j in active:out[j]+=min(rooms[j]-out[j],remaining*weights[j]/w)
 return out
HELPER="""import random,math
def allocate(budget,weights,rooms):
 out=[0.]*3
 for _ in range(3):
  active=[j for j in range(3) if rooms[j]-out[j]>1e-9]
  remaining=budget-sum(out)
  if not active or remaining<=1e-9:break
  w=sum(weights[j] for j in active)
  for j in active:out[j]+=min(rooms[j]-out[j],remaining*weights[j]/w)
 return out
def connect(a,before,credit,year):
 # Candidate: direct practice is already realized, subtract it from discretionary budget.
 # Passive part uses actual post-practice annual increment, not a second daily gain.
 r=random.Random(f"budget:{a['id']}:{year}")
 exposure=a.get('research_exposure',[0.,0.,0.]);total=sum(exposure)
 strength=min(1.,total)
 weights=[(1-strength)/3+strength*(.14+.58*x/total) if total else 1/3 for x in exposure]
 base=[u+min(0,v-u)+.5*max(0,v-u) for u,v in zip(before,a['skill'])]
 room=sum(max(0,c-u) for c,u in zip(a['talent'],before))
 budget=min(room,6.5*a['research_eff']*math.exp(r.gauss(-.045,.30)))
 if r.random()<.065:budget+=min(14.,room*.30)*a['research_eff']
 remaining=max(0,budget-sum(credit))
 rooms=[max(0,max(before[j],a['talent'][j])-base[j]) for j in range(3)]
 out=allocate(remaining,weights,rooms)
 assert sum(out)<=remaining+1e-8
 assert all(0<=x<=r+1e-8 for x,r in zip(out,rooms))
 a['skill']=[max(0,u+x) for u,x in zip(base,out)]
"""
if __name__=='__main__':run()
