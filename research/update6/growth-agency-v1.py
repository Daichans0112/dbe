"""Paired growth-only cohorts using actual pinned initial generation and baseline growth.
Candidate allocation replaces part of natural growth; no career survival or match calibration."""
import sys,random,json,tempfile,copy,statistics as st,math
from pathlib import Path
from types import SimpleNamespace
def main():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  import traits,training,awakening
  from roster import make
  traits.EVENTS={};awakening.awaken=lambda *a,**k:None
  n=4000; starts=[]
  for i in range(n):
   r=random.Random(72000+i)
   a=make(r,i+1,'C');a.update(age=r.choice([18,18,19,22,22,25]),foundation_policy=1,match_model=2)
   traits.initialize_traits(a,r);starts.append(a)
  results={}
  for model,plan in [('current','balanced'),('current','focus'),('A','balanced'),('A','focus'),('B','balanced'),('B','focus')]:
   peak=[];final=[];initial=[];gains=[];totals=[];early=[];ss=0;focusdiff=[];capgain=[]
   for i,start in enumerate(starts):
    p=SimpleNamespace(id=start['id'],role='P',league='first',ability=copy.deepcopy(start),fatigue=0.,injured_until=0,rest_until=0,form=0)
    a=p.ability;ini=st.mean(a['skill']);initial.append(ini);best=ini;bestss=max(a['skill'])>100;cap0=sum(a['talent'])
    for y in range(12):
     before=a['skill'][:];age=a['age'];r=random.Random(900000+i*20+y)
     if model=='current':
      if plan=='focus':
       for day in range(143):
        p.fatigue=0.;training.daily(p,'strikeout',day,143)
      traits.develop(p,r,2027+y)
     else:
      # Preserve existing annual aging, noise and natural growth, then replace
      # positive growth budget with mixed passive/allocated components.
      traits.develop(p,r,2027+y)
      if age<a['peak']:
       natural=[max(0,v-u) for u,v in zip(before,a['skill'])]
       loss=[min(0,v-u) for u,v in zip(before,a['skill'])]
       rng=random.Random(1800000+i*20+y)
       # Stable player efficiency, annual variation. No per-plan random reroll.
       eff=math.exp(random.Random(330000+i).gauss(-.045,.30))
       variation=math.exp(rng.gauss(-.02,.20)) if model=='B' else 1.
       passive=.65 if model=='A' else .45
       weights=[1/3]*3 if plan=='balanced' else [.72,.14,.14]
       budget=sum(natural)*(1-passive)*eff*variation
       if model=='B':
        budget+=min(3.,sum(max(0,c-v) for c,v in zip(a['talent'],before))*.04)*eff
        if rng.random()<.08:
         j=0 if plan=='focus' else rng.randrange(3)
         a['talent'][j]=min(max(100,a['talent'][j]),a['talent'][j]+rng.uniform(1,4))
       for j in range(3):
        a['skill'][j]=max(0,min(max(before[j],a['talent'][j]),before[j]+loss[j]+passive*natural[j]+budget*weights[j]))
     delta=[v-u for u,v in zip(before,a['skill'])]
     if age<start['peak']:
      gains.extend(delta);totals.append(sum(delta))
     best=max(best,st.mean(a['skill']));bestss|=max(a['skill'])>100
     if y==2:early.append(a['skill'][0]-start['skill'][0])
    peak.append(best);final.append(st.mean(a['skill']));ss+=bestss;focusdiff.append(a['skill'][0]-st.mean(a['skill'][1:]));capgain.append(sum(a['talent'])-cap0)
   order=sorted(range(n),key=lambda i:(initial[i],i));top=set(sorted(range(n),key=lambda i:(peak[i],i))[-n//4:]);bottom=order[:n//4]
   results[model+'_'+plan]=dict(initial=st.mean(initial),peak=st.mean(peak),final=st.mean(final),corr=st.correlation(initial,peak),mobility=sum(i in top for i in bottom)/len(bottom),gain5=sum(x>=5 for x in gains)/len(gains),gain10=sum(x>=10 for x in gains)/len(gains),gain15=sum(x>=15 for x in gains)/len(gains),annual_total=st.mean(totals),annual_n=len(totals),axis_n=len(gains),ss=ss/n,early=st.mean(early),focusdiff=st.mean(focusdiff),capgain=st.mean(capgain))
  assert all(math.isfinite(v) for row in results.values() for v in row.values())
  print(json.dumps(dict(n=n,test='PASS',results=results),indent=2))
if __name__=='__main__':main()
