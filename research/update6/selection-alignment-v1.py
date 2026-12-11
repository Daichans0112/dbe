"""Selection alignment probe: neutral analytic PA value vs actual held-out match outcomes.
Research only. Fixed equal-sum profiles; not a full manager or contract model."""
import json,tempfile,sys,random,copy,contextlib,io,statistics as st,inspect,types,math
from pathlib import Path
PROFILES={'balanced':(60,60,60),'axis0':(90,45,45),'axis1':(45,90,45),'axis2':(45,45,90),'extreme0':(110,35,35),'extreme1':(35,110,35),'extreme2':(35,35,110),'neutral':(50,50,50)}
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
  def expected(values,role):
   c,w,e=ratings(values,'B',2) if role=='B' else (0,0,0)
   k,h,z=ratings(values,'P',2) if role=='P' else (0,0,0)
   bb=adj(bases[0],.65*e-.45*z)
   strike=(1-bb)*adj(bases[1],-.23*c+.40*k)
   hr=(1-bb-strike)*adj(bases[2],.75*w-.32*h)
   hit=(1-bb-strike-hr)*adj(bases[3],.18*c-.18*h)
   double=adj(.19,.18*w);triple=(1-double)*.025
   run=bb*.33+hr*1.4+hit*((1-double-triple)*.47+double*.78+triple*1.09)-(1-bb-hr-hit)*.27
   return run if role=='B' else -run
  def value(p):
   role=p.role
   neutral=expected([50]*3,role)
   slope=(expected([51]*3,role)-neutral)/3
   assert slope>0
   return 150+(expected(effective(p.ability),role)-neutral)/slope+1.6*p.form-.3*p.fatigue
  def runs(s):return sum(s.get(k,0)*v for k,v in {'1B':.47,'2B':.78,'3B':1.09,'HR':1.4,'BB':.33,'K':-.27,'OUT':-.27,'DP':-.54,'SF':-.1,'ROE':.25}.items())
  rows=[];swaps=[]
  for role in ('B','P'):
   for name,v in PROFILES.items():
    rng=random.Random(100)
    first=[];farm=[]
    for i in range(13):
     for group,league,skill in [(first,'first',[60]*3),(farm,'farm',[40]*3)]:
      a=make(rng,len(group)+(100 if league=='farm' else 1),POSITIONS[i%9] if role=='B' else 'C')
      a.update(skill=skill,foundation_policy=1,technologies=[],apt={pos:60 for pos in POSITIONS})
      group.append(Player(a['id'],role,a,0,league))
    target=farm[0];target.ability['skill']=list(v)
    fn=roster_policy.choose_batter_swap if role=='B' else lambda a,b,d:roster_policy.choose_pitcher_swap(a,b,d,6)
    roster_policy.selection_value=form.selection_value
    before=fn(first,farm,0)
    roster_policy.selection_value=value
    after=fn(first,farm,0)
    swaps.append(dict(role=role,profile=name,raw=form.selection_value(target),candidate=value(target),current_swap=before,candidate_swap=after))
  for seed in range(562,568):
   rng=random.Random(seed)
   clubs=[{role:[make(rng,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
   for club in clubs:
    for group in club.values():
     for a in group:a.update(foundation_policy=1,skill=[50]*3,technologies=[])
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
