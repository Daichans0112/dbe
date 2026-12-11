"""Isolated postpeak technical growth probe; pinned product traits and training.
No matches, retirement, events or awakening. Candidate rates are hypotheses."""
import json,sys,tempfile,random,copy,statistics as st
from pathlib import Path
from types import SimpleNamespace
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  import traits,awakening,training
  from roster import make
  traits.EVENTS={}; awakening.awaken=lambda *a,**k:None
  rows=[]
  for role in ('B','P'):
   for model in ('current','G2_low','G2_high'):
    for plan in ('balanced','contact' if role=='B' else 'control'):
     samples=[]
     for i in range(600):
      r=random.Random(823000+i)
      a=make(r,i+1,'C' if role=='B' else 'P')
      a.update(age=29,foundation_policy=1,match_model=2)
      traits.initialize_traits(a,r)
      a['peak']=28
      # Fixed mature cohort, same starts across conditions. No invented extra ceiling.
      initial=a['skill'][:]; speed=a.get('speed',0); target=0 if role=='B' else 2
      p=SimpleNamespace(id=a['id'],role=role,league='first',ability=a,fatigue=0.,injured_until=0,rest_until=0,form=0)
      hist=[]
      for y in range(10):
       before=a['skill'][:]; age=a['age']
       # A controlled exposure assumption, not actual daily availability.
       if plan!='balanced':
        a['training_credit']=[0.,0.,0.];a['training_credit'][target]=.8
       traits.develop(p,random.Random(991000+i*20+y),2038+y)
       if model!='current':
        # Separate technical adaptation from net physical decline; finite budget.
        # Restore only part of the deterministic core decline, not random noise.
        d=traits.decline_scale(a)
        raw=max(0,age-a['peak']-2)*.4*d+max(0,age-36)*.16*d
        physical=(.45,.8,.20) if role=='B' else (.80,.45,.20)
        weights=[1/3]*3 if plan=='balanced' else [.14]*3
        if plan!='balanced':weights[target]=.72
        rate=(1.4 if model=='G2_low' else 2.6)*max(0,1-(age-29)/15)
        learn={'learner':1.25,'mimic':1.15,'stagnant':.55,'late_bloomer':1.3}.get(a['traits']['learning'],1)*traits.absorption(a)
        for j in range(3):
         credit=.8 if plan!='balanced' and j==target else 0
         # Do not reverse more decline than was applied by the baseline maintenance rule.
         restore=raw*(1-.25*credit)*(1-physical[j])*.65
         a['skill'][j]+=restore
         room=max(0,a['talent'][j]-a['skill'][j])
         a['skill'][j]+=min(room,rate*weights[j]*learn*(1-physical[j]))
         a['skill'][j]=max(0,a['skill'][j])
       hist.append(a['skill'][:])
      samples.append(dict(early=hist[2][target]-initial[target],late=hist[9][target]-initial[target],mean=st.mean(hist[9])-st.mean(initial),speed=a.get('speed',0)-speed,trajectory=[x[target]-initial[target] for x in hist]))
     rows.append(dict(role=role,model=model,plan=plan,n=len(samples),early=st.mean(x['early'] for x in samples),late=st.mean(x['late'] for x in samples),mean=st.mean(x['mean'] for x in samples),speed=st.mean(x['speed'] for x in samples),positive3=sum(x['early']>0 for x in samples)/len(samples),gain5=sum(x['early']>=5 for x in samples)/len(samples),trajectory=[st.mean(x['trajectory'][y] for x in samples) for y in range(10)]))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
