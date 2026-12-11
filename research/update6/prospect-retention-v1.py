"""Matched initial entrant survival and growth comparison, using real daily checkpoint and contract market.
Temporary source instrumentation only. All players share balanced model G/H; no product changes."""
import sys,random,json,tempfile,statistics as st,math,contextlib,io
from pathlib import Path
from collections import Counter
def run():
 with tempfile.TemporaryDirectory() as tmp:
  bundle=json.loads(Path('pinned/engine_bundle.json').read_text())
  for k,v in bundle.items():
   assert Path(k).name==k and k.endswith('.py')
   if k=='traits.py':
    anchor=" physical_age=max(0,age-27)"
    assert v.count(anchor)==1
    v=v.replace(" credit=a.pop('training_credit',[0.,0.,0.])"," credit=a.pop('training_credit',[0.,0.,0.])\n research_before=a['skill'][:]")
    v=v.replace(anchor," if a.get('research_growth') and age<peak:\n  from research_growth import apply_growth\n  apply_growth(a,research_before,year,credit)\n"+anchor)
    anchor=" a.setdefault('turning_points',[]);a.setdefault('legacy',[])"
    assert v.count(anchor)==1
    v=v.replace(anchor,anchor+"\n from research_growth import initialize\n initialize(a)")
   (Path(tmp)/k).write_text(v)
  (Path(tmp)/'research_growth.py').write_text(HELPER)
  sys.path.insert(0,tmp)
  import research_growth as rg
  from checkpoint import new
  from daily_checkpoint import advance_days
  from contracts import initialize
  from player_store import Player
  import retirement
  original_exit=retirement.observable_exit
  def exit_with_scout(p,year,score,war,benchmark,days):
   voluntary,release=original_exit(p,year,score,war,benchmark,days)
   if not rg.SCOUT:return voluntary,release
   a=p.ability;age=a['age'];peak=a.get('peak',age)
   if age>=peak or age>=28:return voluntary,release
   # No access to undiscovered reserve. Noisy scouting proxy, not omniscient GM.
   noise=rg.rng(a,'scout-prospect').gauss(0,7)
   observed=st.mean(a['talent'])+noise
   projected=max(0,observed-score)/max(1,peak-age)
   credit=min(5.,projected)
   return voluntary,release*(1-.4*credit/5)
  retirement.observable_exit=exit_with_scout
  rows=[]
  for seed in (515,516,517):
   for model in ('G','G_scout'):
    rg.SCOUT=model=='G_scout'
    rg.MODE='G'
    s=new(seed,teams=4,games=(143,120),foundation_policy=1);s['match_model']=2
    with contextlib.redirect_stdout(io.StringIO()):
     s=advance_days(s,1,True)
     s['economy_policy']=3;s['career_reentry']=1;s['market_evidence']=1;s['valuation_policy']=1
     s['economy']=initialize(s,[Player(**p) for p in s['partial']['players']])
     for p in s['partial']['players']:
      if p['league']=='first':p['ability']['registration']=dict(year=s['next_year'],days=1)
     entrants={p['id']:(st.mean(p['ability']['skill']),p['role']) for p in s['partial']['players'] if p['ability'].get('profile',{}).get('entry_route','不明')!='不明'}
     peaks={i:x[0] for i,x in entrants.items()}; wars=Counter();first=set();annual=[]
     initial={p['id']:dict(skill=p['ability']['skill'][:],talent=p['ability']['talent'][:],age=p['ability']['age'],role=p['role'],gifted=p['ability']['traits']['potential'] in ('genius','exceptional')) for p in s['partial']['players'] if p['id'] in entrants}
     exits={}; farm_games=Counter(); first_games=Counter()
     active_years=Counter(); axispeak={i:max(v['skill']) for i,v in initial.items()}; peakgap={i:sum(max(0,c-u) for c,u in zip(v['talent'],v['skill'])) for i,v in initial.items()}
     previous={i:dict(age=v['age'],skill=v['skill'],talent=v['talent'],league='farm') for i,v in initial.items()}
     for y in range(12):
      old_event_n=len(s['events'])
      s=advance_days(s,143,share_archive=True)
      h=s['history'][-1];yr=h['year']; war=h['awards']['war']
      reasons={e['id']:e['event'] for e in s['events'][old_event_n:] if 'id' in e and e.get('event') in ('no_offer_retire','voluntary_retire','release','market_continue')}
      for p in s['players']:
       i=p['id'];a=p['ability']
       if i not in initial:continue
       axispeak[i]=max(axispeak[i],max(a['skill']))
       farm_games[i]+=p['records'].get(str(yr)+':farm',{}).get('G',0)
       first_games[i]+=p['records'].get(str(yr)+':first',{}).get('G',0)
       if previous[i]['league'] in ('first','farm'):active_years[i]+=1
       if i not in exits and p['league'] not in ('first','farm'):
        exits[i]=dict(year=yr,age=a['age'],reason=reasons.get(i,'unknown'),skill=st.mean(a['skill']),gap=sum(max(0,c-u) for c,u in zip(a['talent'],a['skill'])),years=active_years[i],farm_games=farm_games[i],first_games=first_games[i])
       previous[i]=dict(age=a['age'],skill=a['skill'][:],talent=a['talent'][:],league=p['league'])
      for p in s['players']:
       i=p['id'];a=p['ability']
       if False:
        entrants[i]=(st.mean(a['skill']),p['role']);peaks[i]=entrants[i][0]
       if i in entrants:
        peaks[i]=max(peaks[i],st.mean(a['skill']))
        wars[i]+=war.get(str(i),war.get(i,0))
        if p['records'].get(str(yr)+':first',{}).get('G',0)>0:first.add(i)
      active=[p for p in s['players'] if p['league'] in ('first','farm')]
      assert len(active)==208
      annual.append(dict(year=yr,mean=st.mean(st.mean(p['ability']['skill']) for p in active),ss=sum(max(p['ability']['skill'])>100 for p in active),leagues=h['leagues'],titles=h['awards']['titles']))
     # Fixed initial entrants only, same initial skill and ID across conditions.
     eligible=[p for p in s['players'] if p['id'] in entrants ]
     ids=[p['id'] for p in eligible];assert len(ids)==8
     low=set(sorted(ids,key=lambda i:(entrants[i][0],i))[:len(ids)//4]);top=set(sorted(ids,key=lambda i:(peaks[i],i))[-len(ids)//4:])
     rows.append(dict(seed=seed,model=model,n=len(ids),mobility=len(low&top)/len(low),promotion=len(low&first)/len(low),war_low=st.mean(wars[i] for i in low),war_all=st.mean(wars[i] for i in ids),retired=sum(p['league']=='retired' for p in eligible),peak=st.mean(peaks[i] for i in ids),annual=annual,entrants=[dict(id=i,initial=initial[i],low=i in low,peak=peaks[i],axispeak=axispeak[i],war=wars[i],farm_games=farm_games[i],first_games=first_games[i],active_years=active_years[i],exit=exits.get(i)) for i in sorted(ids)]))
  print(json.dumps(dict(test='PASS',rows=rows),indent=2))
HELPER="""import math,random
MODE='current'
SCOUT=False
def rng(a,tag):
 return random.Random(f"research-growth:{a.get('world_seed',0)}:{a['id']}:{tag}")
def initialize(a):
 if MODE=='current':return
 r=rng(a,'latent');mix=.65 if MODE=='E' else .35
 common=r.gauss(0,9 if MODE=='E' else 15)
 gifted=a['traits']['potential'] in ('genius','exceptional')
 original=a['talent'][:]
 if MODE in ('G','H'):mix=.75 if gifted else .50
 a['talent']=[max(a['skill'][j],min(max(100,c),mix*c+(1-mix)*50+common+r.gauss(0,8))) for j,c in enumerate(a['talent'])]
 if MODE in ('G','H') and gifted:a['talent']=[max(c,.90*old) for c,old in zip(a['talent'],original)]
 a['research_growth']=MODE
 a['research_eff']=math.exp(r.gauss(-.10,.48))
 a['research_hidden']=[max(0,r.gauss(7,8)) for _ in range(3)]
 if r.random()<.06:a['research_hidden'][r.randrange(3)]+=r.uniform(15,30)
def apply_growth(a,before,year,credit):
 # Baseline includes existing annual credit; no explicit protagonist training.
 # All NPCs use balanced allocation; candidate is approximate, not exact v4.
 r=rng(a,year);eff=a['research_eff'];model=a['research_growth']
 if not a.get('research_discovered') and r.random()<.14*min(1.5,eff):
  j=r.randrange(3);h=a['research_hidden'][j]
  a['talent'][j]+=min(h,max(100,a['talent'][j],120 if h>=20 else 100)-a['talent'][j])
  a['research_discovered']=True
 natural=[max(0,v-u) for u,v in zip(before,a['skill'])]
 base=[u+min(0,v-u)+.5*n for u,v,n in zip(before,a['skill'],natural)]
 room=sum(max(0,c-u) for c,u in zip(a['talent'],before))
 budget=min(room,(6.5 if model=='G' else 8.0 if model=='H' else 5.5)*eff*math.exp(r.gauss(-.045,.30)))
 if r.random()<.065:budget+=min(14.,room*.30)*eff
 for _ in range(3):
  active=[j for j in range(3) if max(before[j],a['talent'][j])-base[j]>1e-9]
  if not active or budget<=1e-9:break
  share=budget/len(active)
  for j in active:
   gain=min(share,max(before[j],a['talent'][j])-base[j]);base[j]+=gain;budget-=gain
 a['skill']=[max(0,v) for v in base]
"""
if __name__=='__main__':run()
