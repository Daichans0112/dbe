"""Thirty-year demographic and coherent candidate audit. Existing NPC practice plus matched weekly veteran stress. No product changes."""
import sys,random,json,tempfile,statistics as st,math,contextlib,io,os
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
    v=v.replace(" credit=a.pop('training_credit',[0.,0.,0.])"," credit=a.pop('training_credit',[0.,0.,0.])\n research_before=a['skill'][:]\n a.pop('research_mature_exposure',None)")
    v=v.replace(anchor," if a.get('research_growth') and age<peak:\n  from research_growth import apply_growth\n  apply_growth(a,research_before,year,credit)\n a.pop('research_exposure',None)\n"+anchor)
    anchor=" a.setdefault('turning_points',[]);a.setdefault('legacy',[])"
    assert v.count(anchor)==1
    v=v.replace(anchor,anchor+"\n from research_growth import initialize\n initialize(a)")
   if k=='training.py':
    anchor="  a.setdefault('training_credit',[0.,0.,0.])[j]+=min(1.,eff)/(season_days*(1+max(0,p.fatigue)*.1))"
    assert v.count(anchor)==1
    v=v.replace(anchor,"  from research_growth import mature_daily\n  mature_daily(p,j,eff,season_days)")
    anchor=" j=PLANS[p.role][plan]\n # Redistribute"
    assert v.count(anchor)==1
    v=v.replace(anchor," j=PLANS[p.role][plan]\n if a.get('research_growth') and a['age']<a['peak']:\n  e=a.setdefault('research_exposure',[0.,0.,0.]);e[j]+=eff/season_days/(1+max(0,p.fatigue)*.1)\n # Redistribute")
   if k=='integrated.py' and os.getenv('RESEARCH_STRESS')=='1':
    anchor="  if day%7==0:\n   reviving=set()"
    assert v.count(anchor)==1
    v=v.replace(anchor,"  if day%7==0:\n   for p in players:\n    if p.league in ('first','farm') and p.ability['age']>=p.ability['peak'] and p.id not in active_projects and p.id!=focus:\n     exercise_player(p,'contact' if p.role=='B' else 'control',day)\n   reviving=set()")
   if k=='match.py' and os.getenv('RESEARCH_COMPETITION')=='1':
    for old,new in [('(.45,.55,.75,.18)','(.65,.45,.75,.18)'),('+.28*k','+.40*k'),('-.25*h','-.32*h'),('-.12*h','-.18*h')]:
     assert v.count(old)==1
     v=v.replace(old,new)
   (Path(tmp)/k).write_text(v)
  (Path(tmp)/'research_growth.py').write_text(HELPER)
  sys.path.insert(0,tmp)
  import research_growth as rg
  from checkpoint import new
  from daily_checkpoint import advance_days
  from offseason import finish
  from contracts import initialize
  from player_store import Player
  rows=[]
  # G and G_daily must have identical starting abilities and latent ceilings.
  entry_reference={}
  for seed in (int(os.getenv('RESEARCH_SEED','519')),):
   for model in (os.getenv('RESEARCH_MODEL','current'),):
    rg.MODE=model
    rg.AUDIT.clear()
    s=new(seed,teams=12,games=(143,120),foundation_policy=1);s['match_model']=2
    with contextlib.redirect_stdout(io.StringIO()):
     s=advance_days(s,1,True)
     s['economy_policy']=3;s['career_reentry']=1;s['market_evidence']=1;s['valuation_policy']=1
     s['economy']=initialize(s,[Player(**p) for p in s['partial']['players']])
     for p in s['partial']['players']:
      if p['league']=='first':p['ability']['registration']=dict(year=s['next_year'],days=1)
     entrants={p['id']:(st.mean(p['ability']['skill']),p['role']) for p in s['partial']['players'] if p['ability'].get('profile',{}).get('entry_route','不明')!='不明'}
     peaks={i:x[0] for i,x in entrants.items()}; wars=Counter();first=set();annual=[]
     initial={p['id']:dict(skill=p['ability']['skill'][:],talent=p['ability']['talent'][:],age=p['ability']['age'],role=p['role'],gifted=p['ability']['traits']['potential'] in ('genius','exceptional')) for p in s['partial']['players'] if p['id'] in entrants}
     signature={i:(v['skill'],v['talent'],v['age'],v['role']) for i,v in initial.items()}
     if model=='G':entry_reference[seed]=signature
     if model=='G_daily' and seed in entry_reference:assert signature==entry_reference[seed], 'G and G_daily initialization diverged'
     exits={}; farm_games=Counter(); first_games=Counter()
     active_years=Counter(); axispeak={i:max(v['skill']) for i,v in initial.items()}; peakgap={i:sum(max(0,c-u) for c,u in zip(v['talent'],v['skill'])) for i,v in initial.items()}
     previous={i:dict(age=v['age'],skill=v['skill'],talent=v['talent'],league='farm') for i,v in initial.items()}
     for y in range(30):
      old_event_n=len(s['events'])
      rg.AUDIT.clear()
      # Explicit focal practice if a focus exists; CPU remains existing policy.
      if s.get('focus') is not None:
       focal=next((p for p in (s.get('partial',{}).get('players',[]) if s.get('partial') else s['players']) if p['id']==s['focus']),None)
       if focal and focal['league'] in ('first','farm'):
        s['season_training']=dict(id=focal['id'],plan='contact' if focal['role']=='B' else 'control')
      s=advance_days(s,143,True,share_archive=True)
      pre={p['id']:p for p in s['offseason']['result']['players'] if p['league'] in ('first','farm')}
      yr=s['next_year']
      s=finish(s)
      h=s['history'][-1];war=h['awards']['war']
      post={p['id']:p for p in s['players'] if p['league'] in ('first','farm')}
      outgoing=set(pre)-set(post);incoming=set(post)-set(pre)
      assert len(outgoing)==len(incoming)
      def age(p):return p['ability']['age']
      def band(p):return 'u25' if age(p)<25 else '25_29' if age(p)<30 else '30_34' if age(p)<35 else '35_39' if age(p)<40 else '40_44' if age(p)<45 else '45_49' if age(p)<50 else '50plus'
      def promising(p):
       a=p['ability'];return age(p)<25 and age(p)<a['peak'] and st.mean(a['talent'])>=65 and st.mean(a['talent'])-st.mean(a['skill'])>=10
      stats=Counter()
      for p in pre.values():
       a=p['ability'];b=band(p);record=p['records'].get(str(yr)+':first',{})
       stats['active_'+b]+=1;stats['first_'+b]+=int(p['league']=='first')
       stats['played_'+b]+=int(record.get('G',0)>0)
       stats['promising_at_risk']+=int(promising(p))
       if p['role']=='B':
        stats['PA_'+b]+=sum(record.get(k,0) for k in ('1B','2B','3B','HR','K','OUT','DP','ROE','BB','SF'))
       else:stats['outs_'+b]+=record.get('O',0)
       if p['id'] in outgoing:
        stats['exit_'+b]+=1
        stats['promising_exit']+=int(promising(p))
        stats['prepeak_exit']+=int(age(p)<a['peak'])
        stats['voluntary_exit']+=int(any(e.get('id')==p['id'] and e.get('event')=='voluntary_retire' for e in s['events'][old_event_n:]))
      stats['entries']=len(incoming);stats['exits']=len(outgoing)
      stats['rookies']=sum(e.get('event')=='rookie' for e in s['events'][old_event_n:])
      stats['max_age']=max(map(age,pre.values()))
      stats['max_age_next']=max(map(age,post.values()))
      stats['age_sum']=sum(map(age,pre.values()))
      stats['age50_unique']=sorted(p['id'] for p in pre.values() if age(p)>=50)
      stats['age45_unique']=sorted(p['id'] for p in pre.values() if age(p)>=45)
      stats['promising_exit_detail']=[dict(id=i,age=age(pre[i]),skill=st.mean(pre[i]['ability']['skill']),talent=st.mean(pre[i]['ability']['talent'])) for i in sorted(outgoing) if promising(pre[i])]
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
      assert len(active)==624
      annual.append(dict(year=yr,mean=st.mean(st.mean(p['ability']['skill']) for p in active),ss=sum(max(p['ability']['skill'])>100 for p in active),practice=dict(rg.AUDIT),demography=dict(stats),leagues=h['leagues'],titles=h['awards']['titles']))
     # Fixed initial entrants only, same initial skill and ID across conditions.
     eligible=[p for p in s['players'] if p['id'] in entrants ]
     ids=[p['id'] for p in eligible];assert len(ids)==24
     low=set(sorted(ids,key=lambda i:(entrants[i][0],i))[:len(ids)//4]);top=set(sorted(ids,key=lambda i:(peaks[i],i))[-len(ids)//4:])
     rows.append(dict(seed=seed,model=model,n=len(ids),mobility=len(low&top)/len(low),promotion=len(low&first)/len(low),war_low=st.mean(wars[i] for i in low),war_all=st.mean(wars[i] for i in ids),retired=sum(p['league']=='retired' for p in eligible),peak=st.mean(peaks[i] for i in ids),annual=annual,entrants=[dict(id=i,initial=initial[i],low=i in low,peak=peaks[i],axispeak=axispeak[i],war=wars[i],farm_games=farm_games[i],first_games=first_games[i],active_years=active_years[i],exit=exits.get(i)) for i in sorted(ids)]))
  print(json.dumps(dict(test='PASS',competition=os.getenv('RESEARCH_COMPETITION','0'),stress=os.getenv('RESEARCH_STRESS','0'),rows=rows),indent=2))
HELPER="""import math,random
from collections import Counter
AUDIT=Counter()
def mature_daily(p,j,eff,season_days):
 a=p.ability
 step=eff/(season_days*(1+max(0,p.fatigue)*.1))
 credits=a.setdefault('training_credit',[0.,0.,0.])
 AUDIT['sessions']+=1
 AUDIT['role_'+p.role]+=1
 AUDIT['exposure']+=step
 if MODE!='G_daily':
  c=min(1.,eff)/(season_days*(1+max(0,p.fatigue)*.1))
  credits[j]+=c
  AUDIT['credit']+=c
  return
 physical=(.55,.20,.80) if p.role=='B' else (.20,.55,.80)
 room=max(0,a['talent'][j]-a['skill'][j])
 exposure=a.setdefault('research_mature_exposure',[0.,0.,0.])
 exposure[j]+=step
 rate=4*max(.15,1-(max(0,a['age']-29))/18)*physical[j]
 gain=min(room,rate*step*math.exp(-.5*exposure[j])*min(1,room/4))
 a['skill'][j]+=gain
 credits[j]+=step+.20*gain
 AUDIT['direct_gain']+=gain
 AUDIT['positive_sessions']+=int(gain>0)
 AUDIT['credit']+=step+.20*gain
MODE='current'
def rng(a,tag):
 return random.Random(f"research-growth:{a.get('world_seed',0)}:{a['id']}:{tag}")
def initialize(a):
 if MODE=='current':return
 r=rng(a,'latent');mix=.65 if MODE=='E' else .35
 common=r.gauss(0,9 if MODE=='E' else 15)
 gifted=a['traits']['potential'] in ('genius','exceptional')
 original=a['talent'][:]
 if MODE in ('G','H','G_daily'):mix=.75 if gifted else .50
 a['talent']=[max(a['skill'][j],min(max(100,c),mix*c+(1-mix)*50+common+r.gauss(0,8))) for j,c in enumerate(a['talent'])]
 if MODE in ('G','H','G_daily') and gifted:a['talent']=[max(c,.90*old) for c,old in zip(a['talent'],original)]
 a['research_growth']=MODE
 a['research_eff']=math.exp(r.gauss(-.10,.48))
 a['research_hidden']=[max(0,r.gauss(7,8)) for _ in range(3)]
 if r.random()<.06:a['research_hidden'][r.randrange(3)]+=r.uniform(15,30)
def apply_growth(a,before,year,credit):
 # Baseline includes existing annual credit; no explicit protagonist training.
 # Exposure-weighted candidate; matched annual RNG and latent G initialization.
 r=rng(a,year);eff=a['research_eff'];model=a['research_growth']
 if not a.get('research_discovered') and r.random()<.14*min(1.5,eff):
  j=r.randrange(3);h=a['research_hidden'][j]
  a['talent'][j]+=min(h,max(100,a['talent'][j],120 if h>=20 else 100)-a['talent'][j])
  a['research_discovered']=True
 natural=[max(0,v-u) for u,v in zip(before,a['skill'])]
 base=[u+min(0,v-u)+.5*n for u,v,n in zip(before,a['skill'],natural)]
 room=sum(max(0,c-u) for c,u in zip(a['talent'],before))
 budget=min(room,(6.5 if model in ('G','G_daily') else 8.0 if model=='H' else 5.5)*eff*math.exp(r.gauss(-.045,.30)))
 if r.random()<.065:budget+=min(14.,room*.30)*eff
 exposure=a.get('research_exposure',[0.,0.,0.]);total=sum(exposure);strength=min(1.,total)
 weights=[(1-strength)/3+strength*(.14+.58*x/total) if total else 1/3 for x in exposure]
 budget=max(0,budget-sum(credit))
 for _ in range(3):
  active=[j for j in range(3) if max(before[j],a['talent'][j])-base[j]>1e-9]
  if not active or budget<=1e-9:break
  remaining=budget;w=sum(weights[j] for j in active)
  for j in active:
   gain=min(remaining*weights[j]/w,max(before[j],a['talent'][j])-base[j]);base[j]+=gain;budget-=gain
 a['skill']=[max(0,v) for v in base]
"""
if __name__=='__main__':run()
