"""Selection v2: ability-band and opponent sensitivity, compare raw, neutral and opponent-mix proxies against held-out matches."""
import json,tempfile,sys,random,copy,contextlib,io,statistics as st,inspect,types,math
from pathlib import Path
PROFILES={f'{base}_{kind}':tuple(base+x for x in delta) for base in (40,55,70) for kind,delta in [('balanced',(0,0,0)),('axis0',(20,-10,-10)),('axis1',(-10,20,-10)),('axis2',(-10,-10,20))]}
def run():
 with tempfile.TemporaryDirectory() as tmp:
  for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
   assert Path(k).name==k and k.endswith('.py')
   (Path(tmp)/k).write_text(v)
  sys.path.insert(0,tmp)
  from roster import make,POSITIONS
  from league_config import LeagueConfig
  from player_store import Player
  from awards import batting
  from match_model import ratings,G_BASE_OFFSETS
  from dbe_v06 import adj
  from technology import effective
  import match,form,roster_policy
  source=inspect.getsource(match)
  for old,new in [('(.45,.55,.75,.18)','(.65,.45,.75,.18)'),('+.28*k','+.40*k'),('-.25*h','-.32*h'),('-.12*h','-.18*h')]:
   assert source.count(old)==1
   source=source.replace(old,new)
  engine=types.ModuleType('research_match');exec(compile(source,'<research-match>','exec'),engine.__dict__)
  bases=[adj(q,o) for q,o in zip((.078,.21,.027,.295),G_BASE_OFFSETS)]
  def expected(values,role,opponent=(50,50,50)):
   c,w,e=ratings(values,'B',2) if role=='B' else ratings(opponent,'B',2)
   k,h,z=ratings(values,'P',2) if role=='P' else ratings(opponent,'P',2)
   bb=adj(bases[0],.65*e-.45*z)
   strike=(1-bb)*adj(bases[1],-.23*c+.40*k)
   hr=(1-bb-strike)*adj(bases[2],.75*w-.32*h)
   hit=(1-bb-strike-hr)*adj(bases[3],.18*c-.18*h)
   double=adj(.19,.18*w);triple=(1-double)*.025
   run=bb*.33+hr*1.4+hit*((1-double-triple)*.47+double*.78+triple*1.09)-(1-bb-hr-hit)*.27
   return run if role=='B' else -run/max(1e-9,1-bb-hr-hit)
  def value(p):
   role=p.role
   neutral=expected([50]*3,role)
   slope=(expected([51]*3,role)-neutral)/3
   assert slope>0
   return 150+(expected(effective(p.ability),role)-neutral)/slope+1.6*p.form-.3*p.fatigue
  def runs(s):return sum(s.get(k,0)*v for k,v in {'1B':.47,'2B':.78,'3B':1.09,'HR':1.4,'BB':.33,'K':-.27,'OUT':-.27,'DP':-.54,'SF':-.1,'ROE':.25}.items())
  rows=[];swaps=[]
  opponents=[(40,40,40),(50,50,50),(65,65,65),(75,45,45),(45,75,45),(45,45,75)]
  for role in ('B','P'):
   for name,v in PROFILES.items():
    swaps.append(dict(role=role,profile=name,raw=sum(v),neutral=expected(v,role),mixed=st.mean(expected(v,role,o) for o in opponents)))
  for seed in range(568,576):
   rng=random.Random(seed)
   clubs=[{role:[make(rng,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for group in club.values():
     for a in group:a.update(foundation_policy=1,skill=[max(25,min(85,rng.gauss(53,12))) for _ in range(3)],technologies=[])
   for role in ('B','P'):
    for name,v in PROFILES.items():
     roster=copy.deepcopy(clubs);roster[0][role][0]['skill']=list(v)
     with contextlib.redirect_stdout(io.StringIO()):result=engine.season(seed,config=LeagueConfig(4,143),roster=roster,match_model=2)
     p=result['teams'][0][role][0]
     den=batting(p)[2] if role=='B' else p.get('O',0)
     assert den>0
     metric=600*runs(p)/den if role=='B' else -27*p.get('R',0)/den
     rows.append(dict(seed=seed,role=role,profile=name,den=den,metric=metric,HR=p.get('HR',0),BB=p.get('BB',0),K=p.get('K',0),G=p.get('G',0)))
  print(json.dumps(dict(test='PASS',swaps=swaps,rows=rows),indent=2))
if __name__=='__main__':run()
