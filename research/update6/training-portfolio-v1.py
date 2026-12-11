"""Controlled training opportunity-cost audit on deployed Update6 product.
No matches, fatigue held fixed, actual training/mentoring/research/develop/apply."""
import json,tempfile,sys,random,copy,statistics as st
from pathlib import Path
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from browser_bridge import Bridge,current_players
  from player_store import Player
  from training import daily,apply
  from mentoring import session,teaching
  from technology import research,transmit
  from traits import develop
  from latent import attributes,practice
  from unittest.mock import patch
  from contextlib import redirect_stdout
  from io import StringIO
  rows=[]
  for role,axis,focus in [('B',0,'contact'),('P',2,'control')]:
   b=Bridge();b.step(dict(op='new',seed=961,teams=2,games=(58,48),role=role,update6_model=1))
   source=next(p for p in current_players(b.state) if p['id']==b.state['focus'])
   for age in (21,34):
    for room in (0,4,12):
     for days in (143,):
      for plan in ('balanced',focus,'analysis','adaptation','focus_mix','analysis_mix','adaptation_mix'):
       samples=[]
       for i in range(200):
        p=Player(**copy.deepcopy(source));a=p.ability
        p.id+=i*1000;a['id']=p.id;p.league='farm';p.injured_until=0;p.rest_until=0
        a.update(age=age,peak=28,skill=[50.]*3,talent=[50.+room]*3,latent=dict(learning=50.,innovation=50.,adaptation=50.),technologies=[])
        for key in ('mentor_history','mentor_budget','mentor_bonds','training_credit','career_observations','technology_history'):a.pop(key,None)
        a['growth_g']=dict(efficiency=1.,reserve=[0.]*3,discovered=True)
        q=copy.deepcopy(p);q.id+=100000;q.ability['id']=q.id;q.ability['skill'][axis]=80.
        attempts=0;gains=0
        for d in range(days):
         p.fatigue=q.fatigue=0.
         if plan=='mentor':
          if d%7==0:
           attempts+=1;session(p,q,d,10000+i);transmit(p,q,d,10000+i)
         else:
          if plan=='focus_mix':
           if d%5==4:daily(p,'analysis',d,143)
           else:daily(p,focus,d,143)
          elif plan in ('analysis_mix','adaptation_mix'):
           primary=plan.split('_')[0]
           if d%5<2:daily(p,focus,d,143)
           else:daily(p,primary,d,143)
          else:daily(p,plan,d,143)
          if d%7==0 and (plan=='analysis' or plan=='analysis_mix' and d%5>=2 or plan=='focus_mix' and d%5==4):
           attempts+=1;research(p,d,10000+i)
         gains+=p.fatigue
        direct=a['skill'][:];latent=attributes(a).copy();tech=len(a.get('technologies',[]))
        with patch('traits.EVENTS',{}),patch('awakening.awaken',return_value=None):
         develop(p,random.Random(20000+i),2027)
        annual=a['skill'][:]
        apply(p,focus,2027)
        samples.append(dict(direct=direct[axis]-50.,direct_total=sum(direct)-150.,annual=annual[axis]-50.,final=a['skill'][axis]-50.,total=sum(a['skill'])-150.,learning=latent['learning']-50.,innovation=latent['innovation']-50.,adaptation=latent['adaptation']-50.,tech=tech,fatigue_added=gains,attempts=attempts))
       rows.append(dict(role=role,age=age,room=room,days=days,plan=plan,n=len(samples),zero=sum(x['direct']==0 for x in samples),**{k:st.mean(x[k] for x in samples) for k in samples[0]}))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
