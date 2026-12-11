"""Pinned match engine experiment: actual PA context, no product edits.
Synthetic known hitter profiles, fixed craft, cached rating adjustments."""
import sys, tempfile, json, random, contextlib, io, math
from pathlib import Path
from collections import Counter
from dataclasses import replace
import importlib.util
def load(n,f):
 s=importlib.util.spec_from_file_location(n,Path(__file__).with_name(f));m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
base=load('base','repertoire-match-integration.py')
hm=load('hm','hitter-matchup-v2.py')
rep=base.rep
def arsenal(p):
 family={x:k for k,v in base.dev.FAMILIES.items() for x in v}
 shapes={'fastball':(153,0,15),'slider':(137,-18,-5),'curve':(118,-12,-22),'fork':(143,2,-20),'change':(130,12,-8),'run':(145,18,-5),'special':(105,0,-10)}
 weights={k:max(1,v[1]-25)*v[2] for k,v in p.items()}
 return [rep.Pitch('fastball' if family[k]=='fastball' else k,*shapes[family[k]],q,q,50,m/100,weights[k]/sum(weights.values())) for k,(cap,q,m) in p.items()]
def contextual(ps,profile,craft,encounters):
 a=craft/100
 ref=max(p.velocity for p in ps)
 ws=[hm.weakness(p,profile,ref) for p in ps]
 weights=[p.share*math.exp(1.5*w) for p,w in zip(ps,ws)]
 q=[replace(p,share=(1-.45*a)*p.share+.45*a*w/sum(weights)) for p,w in zip(ps,weights)]
 k,h,z,contrast=rep.metrics(q,craft)
 k0,h0,z0,_=rep.metrics(ps,craft)
 matchup=sum(p.share*p.mastery*w for p,w in zip(q,ws))
 familiar=min(2,encounters)*.35*(1-.6*a*contrast)
 return k-k0+matchup-familiar,h-h0+.4*matchup-.5*familiar,z-z0
def run():
 raw=Path('pinned/engine_bundle.json').read_text()
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(raw).items():
   assert Path(k).name==k and k.endswith('.py')
   if k=='match.py':
    anchor="   intentional=(j in d.get('open_base_escape',())"
    assert v.count(anchor)==1
    v=v.replace(anchor,"   if env.get('research_context'):\n    key=(i,j); seen=st.setdefault('research_seen',{}); count=seen.get(key,0); seen[key]=count+1\n    dk,dh,dz=env['research_context'](a,d,i,j,count); k+=dk;h+=dh;z+=dz\n"+anchor)
    anchor2=' for t in teams:\n  ranked=sorted'
    assert v.count(anchor2)==1
    v=v.replace(anchor2,' for team_index,t in enumerate(teams):t[\'research_team\']=team_index\n'+anchor2)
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
   profiles=list(hm.profiles.values())
   for plan in ('focus','expand'):
    for mode in ('static','zero_hook','context'):
     ps=[arsenal(base.dev.career(seed*100+i,plan)) for i in range(13)]
     deltas=[tuple(y-x for x,y in zip(base.metrics(base.dev.gen(seed*100+i)),base.metrics(base.dev.career(seed*100+i,plan)))) for i in range(13)]
     cache={(i,b,e):contextual(p,prof,65,e) for i,p in enumerate(ps) for b,prof in enumerate(profiles) for e in range(3)}
     calls=[0];target=[None];counts=Counter()
     def rating(values,role,policy):
      v=original(values,role,policy)
      if role=='P':
       j=calls[0];calls[0]+=1
       if j<13:return tuple(x+y for x,y in zip(v,deltas[j]))
      return v
     def identify(day,teams,roster):
      target[0]=teams[0]
      for t in teams:
       ready=[q for q in range(len(t['B'])) if t['bi'][q]<=day]
       t['daily_line']=sorted(ready,key=lambda q:sum(t['b'][q])*.25-t['bl'][q]*.45+(1.5 if q<9 else 0),reverse=True)[:9]
     # Avoid daily callback changing lineup: identify by unique team dict identity
     # via first generator yield, instead tag the teams in source at creation.
     def hook(a,d,i,j,count):
      if d.get('research_team')!=0:return (0.,0.,0.)
      counts[min(count,2)]+=1
      return cache[j,(i+int(a['research_team']))%len(profiles),min(count,2)] if mode=='context' else (0.,0.,0.)
     match.ratings=rating
     try:
      with contextlib.redirect_stdout(io.StringIO()):
       result=match.season(seed,config=LeagueConfig(4,143),roster=clubs,match_model=0,environment={'research_context':hook} if mode!='static' else {})
     finally:match.ratings=original
     assert calls[0]==52
     t=result['teams'][0];p=sum((Counter(x) for x in t['P']),Counter());pa=sum(p[k] for k in ('BB','K','HR','1B','2B','3B','OUT','DP','SF','ROE'))
     row=dict(seed=seed,plan=plan,mode=mode,W=t['W'],R=p['R'],O=p['O'],K=p['K'],BB=p['BB'],HR=p['HR'],PA=pa,league_runs=result['runs'])
     if mode=='zero_hook':assert {k:v for k,v in row.items() if k!='mode'}=={k:v for k,v in rows[-1].items() if k not in ('mode','encounters')}
     row['encounters']=dict(counts);rows.append(row)
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
if __name__=='__main__':run()
