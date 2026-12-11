"""Mature daily growth + separate maintenance ledger; isolated pinned engine probe.
Controlled exposure, no match or retirement. Coefficients exploratory."""
import json,sys,tempfile,random,statistics as st,math
from pathlib import Path
from types import SimpleNamespace
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  import traits,awakening
  from roster import make
  traits.EVENTS={};awakening.awaken=lambda *a,**k:None
  rows=[]
  for role in ('B','P'):
   for age0 in (29,34,39):
    for model in ('current','daily_low','daily_high'):
     for days in (0,42,100,143):
      samples=[]
      for i in range(300):
       r=random.Random(823000+i)
       a=make(r,i+1,'C' if role=='B' else 'P')
       a.update(age=age0,foundation_policy=1,match_model=2)
       traits.initialize_traits(a,r);a['peak']=28
       j=0 if role=='B' else 2
       # Compare fixed headroom scenarios, not fitted population ceilings.
       headroom=(0,4,12)[i%3]
       a['talent'][j]=a['skill'][j]+headroom
       p=SimpleNamespace(id=a['id'],role=role,league='first',ability=a,fatigue=0.,injured_until=0,rest_until=0,form=0)
       start=a['skill'][j]; exposure=0.;gain=0.;credit=0.
       eff=({'learner':1.25,'mimic':1.15,'stagnant':.55,'late_bloomer':1.3}.get(a['traits']['learning'],1))*traits.absorption(a)
       for day in range(days):
        step=eff/143
        exposure+=step
        if model!='current':
         room=max(0,a['talent'][j]-a['skill'][j])
         rate=(2.0 if model=='daily_low' else 4.0)*max(.15,1-(age0-29)/18)*(.55 if role=='B' else .8)
         g=min(room,rate*step*math.exp(-.5*exposure)*min(1,room/4))
         a['skill'][j]+=g;gain+=g
         credit+=step+.20*g
        else:credit+=min(1,eff)/143
       assert abs(a['skill'][j]-start-gain)<1e-8
       assert gain<=headroom+1e-8
       a['training_credit']=[0.,0.,0.];a['training_credit'][j]=min(1,credit)
       before=a['skill'][j]
       traits.develop(p,random.Random(991000+i),2038)
       assert 'training_credit' not in a
       samples.append(dict(headroom=headroom,gain=gain,credit=min(1,credit),off=a['skill'][j]-before,net=a['skill'][j]-start))
      for h in (0,4,12):
       q=[x for x in samples if x['headroom']==h]
       rows.append(dict(role=role,age=age0,model=model,days=days,headroom=h,n=len(q),**{k:st.mean(x[k] for x in q) for k in ('gain','credit','off','net')}))
  print(json.dumps(dict(test='PASS',rows=rows)))
if __name__=='__main__':run()
