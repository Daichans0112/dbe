import json,pathlib,sys,copy,random,itertools,statistics
root=pathlib.Path('/tmp/dbe-study');root.mkdir()
bundle=json.load(open('engine_bundle.json'))
# Research-only source injection at the inherited annual growth boundary.
src=bundle['traits.py']
old="delta=min(7 if age<a.get('second_origin_until',0) else 5,max(0,(a['talent'][j]-baseline)/max(1,peak-age)))*learn if age<peak else -max(0,age-peak-2)*.4*decline"
new="delta=(min(max(0,a['talent'][j]-baseline),a['research_curve']['tempo'])*learn if age<peak else -max(0,age-peak-a['research_curve']['plateau'])*a['research_curve']['decline']*decline) if 'research_curve' in a else "+old.split('=',1)[1]
assert src.count(old)==1
src=src.replace(old,new)
old="if age<peak and not a.get('second_origin_until'):delta*=growth_factor(t['timing'],age,peak)"
assert src.count(old)==1
src=src.replace(old,"if age<peak and not a.get('second_origin_until') and 'research_curve' not in a:delta*=growth_factor(t['timing'],age,peak)")
bundle['traits.py']=src
# Independently seeded parameters, no consumption of legacy random stream.
g=bundle['update6_model.py']
g=g.replace('def initialize(a):','def initialize(a):\n    initialize_original(a)\n    if RESEARCH_MODE: initialize_curve(a)\n\ndef initialize_original(a):',1)
g+="""
RESEARCH_MODE=False
def initialize_curve(a):
    from math import exp
    def draw(tag): return stream(a,'curve-v1:'+tag)
    readiness=max(.25,min(.95,draw('readiness').gauss(RESEARCH_MODE[0],.13)))
    tempo=max(.5,min(6.,draw('tempo').gauss(RESEARCH_MODE[1],.85)))
    peak=draw('peak').choices(range(22,35),[1,2,3,5,7,9,10,9,7,5,3,2,1])[0]
    decline=max(.08,min(.55,draw('decline').gauss(RESEARCH_MODE[2],.09)))
    a['research_curve']=dict(readiness=readiness,tempo=tempo,peak=peak,plateau=2,decline=decline)
    a['peak']=peak
    age=a['age']
    for j,t in enumerate(a['talent']):
        # Readiness refers to 18; age-specific starting stock is a provisional trajectory.
        v=t*readiness+max(0,min(age,peak)-18)*tempo
        v-=decline*max(0,age-peak-2)**2/2
        v-=max(0,18-age)*tempo
        a['skill'][j]=max(0,min(t,v))
"""
bundle['update6_model.py']=g
# Keep the save validator and actual daily cap consistent in the annual stress arm.
if 'renewal_first'=='annual_relaxed':
    bundle['development_depth.py']=bundle['development_depth.py'].replace('ANNUAL_LIMIT = 12.','ANNUAL_LIMIT = 120.')
mode='renewal_first'
if mode!='legacy':
    src=bundle['offseason.py']
    old="  o['market']=stage(s,list(store.players.values()),a)"
    assert src.count(old)==1
    src=src.replace(old,"  if 'research_settlement' not in o:\n   from traits import develop\n   rng=random.Random();rng.setstate(tuples(s['rng']))\n   events=[];ids=[]\n   for p in sorted(store.players.values(),key=lambda p:p.id):\n    if p.league in ROSTER_LEAGUES:\n     events.extend(develop(p,rng,s['next_year'],{},world_seed=origin(s),observe=p.id==s.get('focus')))\n     ids.append(p.id)\n    elif p.league=='unsigned':\n     p.ability['age']+=1;ids.append(p.id)\n   o['research_settlement']=dict(year=s['next_year'],ids=ids,events=events)\n   o['result']['players']=json.loads(store.dumps())['players']\n   s['rng']=rng.getstate()\n"+old)
    bundle['offseason.py']=src
    src=bundle['contract_market.py']
    src=src.replace("    events = list(state['offseason'].get('independent_settlement', ()))","    settlement=state['offseason'].get('research_settlement',{})\n    settled=set(settlement.get('ids',[]))\n    events=list(settlement.get('events',[]))+list(state['offseason'].get('independent_settlement',()))")
    src=src.replace("        if p.league=='unsigned' or was_unsigned and p.league in ROSTER_LEAGUES:","        if p.id in settled:\n            pass\n        elif p.league=='unsigned' or was_unsigned and p.league in ROSTER_LEAGUES:")
    bundle['contract_market.py']=src
if mode=='renewal_first':
    src=bundle['contract_market.py']
    start=src.index('    for p in active:\n        key = str(p.id)')
    end=src.index('    rosters = defaultdict(list)',start)
    src=src[:start]+ '\n'.join([
        '    # Renewal candidates and guaranteed contracts precede exit risk.',
        '    for p in active:',
        "        key=str(p.id);current=ledger['active'][key]",
        "        if current['end']>=next_year:continue",
        "        del ledger['active'][key]",
        '        openings[key]=[p.club,p.league,p.role]',
        "        rights[key]='fa' if fa_eligible(ledger,p,institutional) else 'request' if key==requested else 'reserve'",
        '', ''])+src[end:]
    old="    if modern:\n        from market_clearing import clear"
    assert src.count(old)==1
    block=[
        '    # Renewal quotes above are provisional until retention/exit decisions.',
        '    for p in active:',
        '        key=str(p.id);current=old_contracts[key]',
        "        r=Random(stream_seed(seed,'contract-exit-v1',year,p.id))",
        "        voluntary,release=exit_probabilities(p,year,awards['war'],retirement_policy=policy(state),benchmark=baseline[p.role],season_days=days)",
        '        retiring,cut=r.random()<voluntary,r.random()<release',
        "        failed=rights.get(key)=='reserve' and key not in signed",
        '        if not (retiring or cut or failed):continue',
        "        guaranteed=current['end']>=next_year",
        "        prior=ledger['active'].pop(key,None)",
        '        if guaranteed:',
        "            ledger['dead'].append(current)",
        "            if any(v<0 for v in room(ledger,next_year).values()):",
        "                ledger['dead'].pop();ledger['active'][key]=prior;continue",
        '        if key in signed:signed.pop(key);terms.pop(key)',
        '        if p in rosters[p.club,p.league]:rosters[p.club,p.league].remove(p)',
        '        openings[key]=[p.club,p.league,p.role]',
        "        if retiring:exits[key]='voluntary_retire';rights.pop(key,None)",
        "        else:exits[key]='release';rights[key]='released'",
        '    capacity=room(ledger,next_year)',
        '    estimate_cache.clear()',
        '',
        old]
    src=src.replace(old,'\n'.join(block))
    bundle['contract_market.py']=src
# Research isolation: turning-point accept/decline UI not yet moved to pre-market.
# Suppress optional annual turning points in every arm; awakening stays active.
sys.path.insert(0,str(root))
sys.path.insert(1,str(pathlib.Path('architecture/tests').resolve()))
for name,source in bundle.items(): (root/name).write_text(source)
import asr_architecture_run as ar
ar.write_engine(bundle,root)
# simulation_lab may import engine modules before source patching; reload from patched files.
for name in bundle:
    sys.modules.pop(name.removesuffix('.py'),None)
import importlib
importlib.invalidate_caches()
# use the selected architecture's actual match channel adapter

import update6_model as gm,traits,offseason,contract_market,integrated,development_depth as dd,career,browser_bridge
from asr_architecture import allocate,variant_inputs,expanded,equivalent_core,generate_variant,PRACTICE
from asr_rookie_selection import vacancy_selector
from unittest.mock import patch
from math import fsum
from statistics import mean
from random import Random
from player_store import Store,Player
from simulation_lab import advance_season
from browser_bridge import Bridge,current_players
from latent import attributes
from positioning import catching
import collections
import os
seed=int(os.environ['ASR_SEED'])
gm.RESEARCH_MODE=(.54,2.4,.30)
variant='bat5-pitch4-height'
secondary_model='personal3'
balance='coherent'
tail={'reference':'reference','redistribute':'relaxed','coherent':'joint'}[os.environ['ASR_BALANCE']]
# Architecture channel offsets must use the same rating transform as G.
import inspect
from match_model import ratings
import textwrap
ns=dict(ar.__dict__)
exec(textwrap.dedent(inspect.getsource(ar.Study.channels)).replace(',role,0)',',role,2)'),ns)
ar.Study.channels=ns['channels']
assert variant in ar.VARIANTS and 'pitchcraft' not in variant_inputs('P',variant)
class PersistentStudy(ar.Study):
    def profile(self,a,role):
        # Store primitive *increments* in the serialized player, not
        # a process cache. Base legacy natural growth is projected once.
        base=generate_variant(a['skill'],role,self.seed,a['id'],self.spread,self.system)
        saved=a.get('research_primitive_state')
        if balance=='coherent' and saved:
            caps=self.caps(a,role)
            for k in base:
                prior=saved['values'][k]
                change=base[k]-saved['native'][k]
                # Natural positive increments consume actual remaining
                # talent room, not a fresh legacy-axis room. Never
                # reduce already-earned practice merely to enforce a cap.
                base[k]=max(0,prior+min(change,max(0,caps[k]-prior)))
        else:
            for k,v in a.get('research_asr_delta',{}).items():base[k]+=v
        return expanded(role,self.system,base)
    def caps(self,a,role):
        raw=generate_variant(a['talent'],role,self.seed,a['id'],self.spread,self.system)
        if balance!='coherent':return raw
        neutral=generate_variant(a['talent'],role,self.seed,a['id'],0,self.system)
        # High-end contrast attenuation at generation/ceiling only.
        # No universal 100 clamp: rare native talent can still exceed it.
        attenuation={k:max(.15,min(1,(100-neutral[k])/25)) for k in raw}
        blend=.5 if tail in ('relaxed','joint') else 0.
        extra=a.get('research_primitive_expansion',{})
        return {k:neutral[k]+(v-neutral[k])*(attenuation[k]+blend*(1-attenuation[k]))+extra.get(k,0.) for k,v in raw.items()}
    def sync(self,a,role):
        values=self.profile(a,role)
        native=generate_variant(a['skill'],role,self.seed,a['id'],self.spread,self.system)
        a['research_primitive_state']=dict(values={k:values[k] for k in native},native=native)
        return values
for role in ('B','P'):
    ar._study=study=PersistentStudy(seed,variant)
    counts=collections.Counter()
    recruits=[]
    native=integrated.depth_practice
    native_plan=dd.default_plan
    lifetime={}
    def observe_tail(p):
        vals=study.profile(p.ability,p.role)
        v=max(vals[k] for k in variant_inputs(p.role,variant))
        lifetime[p.id]=max(lifetime.get(p.id,-1),v)
    import awakening
    original_awaken=awakening.awaken
    def awaken(p,*args,**kwargs):
        a=p.ability
        study.sync(a,p.role)
        before=study.profile(a,p.role)
        old_native=a['skill'][:]
        event=original_awaken(p,*args,**kwargs)
        if event:
            record=event['secret']
            if record['kind']=='skill_breakthrough':
                j=record['changes']['skill']['index']
                native_gain=a['skill'][j]-old_native[j]
                mapped=generate_variant(a['skill'],p.role,seed,a['id'],0,variant)
                prior=generate_variant(old_native,p.role,seed,a['id'],0,variant)
                # Explicit breakthrough consumes no ordinary practice budget.
                state=a['research_primitive_state']
                native=generate_variant(a['skill'],p.role,seed,a['id'],study.spread,variant)
                for k in state['values']:
                    change=mapped[k]-prior[k]
                    state['values'][k]=max(0,before[k]+change)
                state['native']=native
                caps=study.caps(a,p.role)
                ext=a.setdefault('research_primitive_expansion',{})
                for k,v in state['values'].items():
                    ext[k]=ext.get(k,0)+max(0,v-caps[k])
                counts['awakening_direct_native']+=native_gain
            else:
                study.sync(a,p.role)
            counts['awakening_'+record['kind']]+=1
            observe_tail(p)
        return event
    original_develop=traits.develop
    def develop(p,*args,**kwargs):
        if balance=='coherent':study.sync(p.ability,p.role)
        observe_tail(p)
        a=p.ability
        if tail in ('expansion','joint'):
            # Convert accumulated blocked practice to bounded potential,
            # not immediately realized ability. A separate ledger
            # preserves the original native G reserve and discovery.
            evidence=a.pop('research_blocked_exposure',{})
            ceilings=study.caps(a,p.role)
            extensions=a.setdefault('research_primitive_expansion',{})
            reserves=a.setdefault('research_primitive_reserves',{})
            for k,e in evidence.items():
                rng=Random(f'asr-reserve:{seed}:{p.id}:{k}')
                reserve=reserves.setdefault(k,max(0,rng.gauss(7,5)))
                elite=a['traits']['potential'] in ('genius','exceptional')
                ceiling=ceilings[k]
                limit=120 if elite and reserve>=10 else 100
                gain=min(reserve,max(0,limit-ceiling),.6*e,3.)
                if gain>0:
                    extensions[k]=extensions.get(k,0)+gain
                    reserves[k]-=gain
                    counts['potential_expansion']+=gain
                    counts['expansion_events']+=1
        events=original_develop(p,*args,**kwargs)
        if balance=='coherent':study.sync(p.ability,p.role)
        observe_tail(p)
        return events
    def choose_menu(p):
        # 4th menu is selected via the existing physical menu token.
        keys=list(PRACTICE[p.role]);a=p.ability
        visible=study.profile(a,p.role)
        weights=[allocate(p.role,k,1,variant=variant)['primary'] for k in keys]
        j=max(range(4),key=lambda i:sum(v*(100-visible[k]) for k,v in weights[i].items()))
        return j
    def plan(p):
        j=choose_menu(p)
        score=dd.fatigue_score(p.role,p.fatigue)
        level='light' if score>=40 or p.league=='first' else 'high' if score<15 and p.ability['age']<p.ability['peak'] else 'normal'
        return (dd.CORE[p.role][j] if j<3 else dd.PHYSICAL[p.role][0]),level
    def practice(p,axis,level,day,season_days,**kwargs):
        independent=kwargs.get('independent',False)
        a=p.ability;year=2027+day//365
        score=dd.fatigue_score(p.role,p.fatigue)
        if max(p.injured_until,p.rest_until)>day or score>=80:return False
        ledger=a.get('development_practice',{})
        used=ledger.get('used',0) if ledger.get('year')==year else 0.
        if used>=dd.ANNUAL_LIMIT:return False
        target,load=dd.LEVELS[level]
        fatigue=1-min(.70,score/100)
        eff=(.65+.7*attributes(a)['learning']/100)*traits.absorption(a)
        if a['age']>=a['peak']:eff*=.55*max(.20,1-max(0,a['age']-29)/20)
        budget=min(dd.ANNUAL_LIMIT-used,target*3*eff*fatigue/season_days)
        j=axis if isinstance(axis,int) else 3
        menu=list(PRACTICE[p.role])[j]
        values=study.sync(a,p.role) if balance=='coherent' else study.profile(a,p.role)
        caps=study.caps(a,p.role)
        room={k:max(0,caps[k]-values[k]) for k in variant_inputs(p.role,variant)}
        out=allocate(p.role,menu,budget,room,variant=variant)
        initial_unused=out['unspent_primary']
        if balance!='reference':
            weights=allocate(p.role,menu,1,variant=variant)['primary']
            # Redistribute only within the selected menu, preserving
            # relative weights among trainable components.
            for _ in range(len(room)):
                remaining=budget-fsum(out['primary'].values())
                eligible=[k for k in room if room[k]-out['primary'][k]>1e-10 and weights[k]>0]
                if remaining<=1e-10 or not eligible:break
                total=fsum(weights[k] for k in eligible)
                for k in eligible:
                    out['primary'][k]+=min(room[k]-out['primary'][k],remaining*weights[k]/total)
            out['unspent_primary']=max(0,budget-fsum(out['primary'].values()))
        if tail in ('expansion','joint') and out['unspent_primary']>1e-9 and a['age']<a['peak']:
            ledger2=a.setdefault('research_blocked_exposure',{})
            weights=allocate(p.role,menu,1,variant=variant)['primary']
            for k,w in weights.items():
                ledger2[k]=ledger2.get(k,0)+out['unspent_primary']*w
            counts['blocked_exposure']+=out['unspent_primary']
        counts['allocation_recovered']+=initial_unused-out['unspent_primary']
        counts['true_room_unused']+=max(0,budget-fsum(room.values()))
        if balance=='coherent':
            saved=a['research_primitive_state']['values']
            for k,v in out['primary'].items():saved[k]+=v
        else:
            delta=a.setdefault('research_asr_delta',{})
            for k,v in out['primary'].items():delta[k]=delta.get(k,0)+v
        observe_tail(p)
        applied=fsum(out['primary'].values())
        assert abs(applied+out['unspent_primary']-budget)<1e-8
        a['development_practice']=dict(year=year,used=min(dd.ANNUAL_LIMIT,used+applied))
        secondary=0.
        for k,v in out['secondary'].items():
            row=attributes(a) if k=='learning' else a
            if k=='catching':catching(a)
            old=row[k];caps2=a.setdefault('research_secondary_caps',{})
            if secondary_model=='baseline':
                cap=caps2.setdefault(k,min(100,old+8));raw=v
            else:
                cap=caps2.setdefault(k,min(110,old+Random(f'asr-secondary:{seed}:{p.id}:{k}').uniform(8,35)))
                raw=v*3
                if secondary_model=='personal_soft3':raw*=min(1,max(0,cap-old)/15)
            gain=max(0,min(raw,cap-old))
            counts['secondary_raw_'+k]+=v*(1 if secondary_model=='baseline' else 3)
            counts['secondary_applied_'+k]+=gain
            row[k]+=gain;secondary+=gain
        assert a['development_practice']['used']<=dd.ANNUAL_LIMIT
        p.fatigue+=load*(2 if independent else 1)
        if independent:counts['independent_sessions']+=1
        if level in ('high','limit') and (independent or score>=50):
            rng=Random(f"depth-practice:{a['world_seed']}:{p.id}:{day}")
            if rng.random()<.0015*(1 if level=='high' else 2)*(1+max(0,score-50)/30):
                recovery=dd.recovery_rate(p.role,a['dur'],(a['recovery']-50)/15)
                p.injured_until=dd.injury_deadline(day,p.role,p.fatigue,recovery,rng.randint(2,7))
                counts['practice_injury']+=1
        # G remains in native 3 coordinates. Exposure only; do not
        # also credit the primitive gains to native daily skill.
        if a['age']<a['peak']:
            w=[.2,.2,.2];w[min(j,2)]=.6
            if j==3:w=[1/3]*3
            week=a.get('experience_week')
            bonus=week['weight'] if week and 0<=day-week['day']<7 and not independent else 0.
            for k,v in enumerate(w):dd.focus_exposure(a,k,3*fatigue*v*(1+bonus)/season_days)
            if bonus:counts['match_learning_exposure']+=3*fatigue*bonus/season_days
        else:
            m=a['growth_g'].setdefault('maintenance',[0.,0.,0.])
            for k in range(3):m[k]+=fatigue/season_days/3
        counts['attempts']+=1;counts['requested']+=budget
        counts['primary']+=applied;counts['unused']+=out['unspent_primary']
        counts['secondary']+=secondary
        return True
    # Rookie factory wrapper is instantiated for committed and preview
    # runs separately; do not let previews consume candidate IDs.
    original_fill=career.fill_rookie
    original_finish=browser_bridge.finish
    def finish(state,pid=None):
        local=[]
        fill=vacancy_selector(original_fill,seed,3,study.core,local)
        with patch.object(career,'fill_rookie',fill):
            result=original_finish(state,pid)
        roster={p['id'] for p in current_players(result)}
        for row in local:
            assert row['winner'] in roster
            assert all(x['id'] not in roster for x in row['candidates'] if x['id']!=row['winner'])
        recruits.extend(local)
        return result
    import independent as ind,mentoring
    native_session=integrated.session
    def mentor(p,q,day,seed):
        a=p.ability
        study.sync(a,p.role)
        before=a['skill'][:];talent=a['talent'][:]
        n=len(a.get('mentor_history',[]));load=p.fatigue
        native_session(p,q,day,seed)
        if p.fatigue>load:
            q.fatigue+=.10
            counts['mentor_attempts']+=1
        if len(a.get('mentor_history',[]))==n:return
        entry=a['mentor_history'][-1]
        raw=max(0,entry['gain'])
        a['skill']=before;a['talent']=talent
        values=study.profile(a,p.role)
        teacher=study.profile(q.ability,q.role)
        caps=study.caps(a,p.role)
        keys=variant_inputs(p.role,variant)
        k=max(keys,key=lambda k:teacher[k]-values[k])
        gain=max(0,min(raw,caps[k]-values[k],(teacher[k]-values[k])*.15))
        a['research_primitive_state']['values'][k]+=gain
        entry['gain']=gain;entry['primitive']=k
        yr=str(day//365);a['mentor_budget'][yr]-=raw-gain
        counts['mentor_gain']+=gain
        counts['mentor_blocked']+=raw-gain
        observe_tail(p)
    b=Bridge();rows=[]
    with patch('integrated.depth_practice',practice),patch('integrated.default_plan',plan),patch('browser_bridge.finish',finish),patch('traits.EVENTS',{}),patch('traits.develop',develop),patch('integrated.session',mentor),patch('independent.develop',practice),patch('awakening.awaken',awaken):
        b.step(dict(op='new',seed=seed,role=role,update6_model=1,match_model=2,development_depth=1,experience_focus=1,economy_policy=3,valuation_policy=1))
        for p in current_players(b.state):
            observe_tail(Player(**p))
        # Isolated route checks on cloned players: natural worlds may never
        # exercise a user-selected mentor or unsigned plan.
        pool=[Player(**copy.deepcopy(p)) for p in current_players(b.state) if p['role']==role and p['league']=='farm']
        pupil=min(pool,key=lambda p:mean(p.ability['skill']))
        teacher=max((q for q in pool if q.club==pupil.club and q.id!=pupil.id),key=lambda p:mean(p.ability['skill']))
        prior_counts=counts.copy();prior_tail=lifetime.copy()
        pupil.fatigue=teacher.fatigue=0
        pupil.injured_until=teacher.injured_until=pupil.rest_until=teacher.rest_until=0
        # Find a deterministic actual mentor result, not a mocked outcome.
        for day in range(0,365,7):
            pupil.fatigue=teacher.fatigue=0
            mentor(pupil,teacher,day,seed)
        assert counts['mentor_attempts']>prior_counts['mentor_attempts']
        assert all(e['gain']>=0 for e in pupil.ability.get('mentor_history',[]))
        unsigned=copy.deepcopy(pupil);unsigned.league='unsigned'
        unsigned.fatigue=0;unsigned.injured_until=unsigned.rest_until=0
        assert practice(unsigned,0,'normal',0,143,independent=True)
        assert counts['independent_sessions']==prior_counts['independent_sessions']+1
        # Real box-score observations produce a nonzero experience weight.
        learner=copy.deepcopy(pupil);learner.fatigue=0
        learner.ability['age']=min(learner.ability['age'],learner.ability['peak']-1)
        learner.ability.pop('development_practice',None)
        dd.observe_week(learner,{'K':12,'1B':8,'OUT':10},0)
        assert practice(learner,0,'normal',1,143)
        assert counts['match_learning_exposure']>prior_counts['match_learning_exposure']
        print(json.dumps(dict(route_probe=True,seed=seed,role=role,tail=tail,mentor_attempts=counts['mentor_attempts']-prior_counts['mentor_attempts'],mentor_gain=counts['mentor_gain']-prior_counts['mentor_gain'],independent_sessions=1,match_exposure=counts['match_learning_exposure']-prior_counts['match_learning_exposure'])))
        counts.clear();counts.update(prior_counts)
        lifetime.clear();lifetime.update(prior_tail)
        for _ in range(int(os.environ.get('ASR_YEARS','8'))):
            year=b.state['next_year']
            p=next(p for p in current_players(b.state) if p['id']==b.state['focus'])
            if p['league'] in ('first','farm'):
                b.step(dict(op='season_training',plan='contact' if role=='B' else 'control'))
            if p['league']=='unsigned':
                b.state['independent_plan']='contact' if role=='B' else 'control'
            start=len(b.state['events'])
            advance_season(b,b.step)
            active=[p for p in current_players(b.state) if p['league'] in ('first','farm')]
            assert len(active)==b.state['teams']*52
            for p in current_players(b.state):observe_tail(Player(**p))
            assert abs(counts['requested']-counts['primary']-counts['unused'])<1e-5
            raw=json.dumps(b.state,sort_keys=True)
            restored=json.loads(raw)
            assert [study.core(p['ability'],p['role']) for p in current_players(restored)]==[study.core(p['ability'],p['role']) for p in current_players(b.state)]
            rows.append(dict(year=year,secondary_means={k:mean(vals) for k in ('speed','arm','stamina','field','catching','quick','dur','recovery','learning','adaptation','innovation') if (vals:=[p['ability'].get('latent',{}).get(k,p['ability'].get(k)) for p in active if p['ability'].get('latent',{}).get(k,p['ability'].get(k)) is not None])},means={r:mean(mean(study.core(p['ability'],r)) for p in active if p['role']==r) for r in ('B','P')},events=collections.Counter(e['event'] for e in b.state['events'][start:]),league=b.state['history'][-1]['leagues']['first']))
    print(json.dumps(dict(seed=seed,role=role,variant=variant,secondary_model=secondary_model,balance=balance,tail=tail,lifetime_n=len(lifetime),lifetime_max=max(lifetime.values()),lifetime_tail={str(t):sum(v>t for v in lifetime.values()) for t in (90,100,110,120)},counters=counts,recruits=len(recruits),seasons=rows)))
