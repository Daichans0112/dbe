import collections
import copy
import json
import os
import pathlib
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from functools import lru_cache

from asr_integrated_accounting import SECONDARIES, checkpoint_hash, commit_primary, use_budget

PRODUCT = '3b2048ca5a626f8d6cc64ed3ad0009ff886d9803'
ARCHITECTURE = '9c4d4afe0bc8b6c5fd16377a436e6200e1d028a4'
sandbox = TemporaryDirectory(prefix='dbe-study-')
root = pathlib.Path(sandbox.name)
bundle = json.loads(subprocess.check_output(['git','show',f'{PRODUCT}:engine_bundle.json']))
architecture = root/'architecture'
architecture.mkdir()
if pathlib.Path('architecture/tests').is_dir():
    architecture = pathlib.Path('architecture/tests').resolve()
else:
    for filename in ('asr_architecture.py','asr_architecture_run.py','asr_rookie_selection.py',
                     'asr_phase2_audit.py','asr_phase3_run.py','asr_phase3_model.py',
                     'ability_match_audit.py','simulation_lab.py'):
        (architecture/filename).write_bytes(subprocess.check_output(['git','show',f'{ARCHITECTURE}:tests/{filename}']))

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
# Prior free-order research allows one basic and one special, in either order.
# Keep native eligibility, rates and RNG, and prevent a second award in one year.
if os.environ.get('ASR_AWAKENING','free_order')=='free_order':
    awake=bundle['awakening.py']
    old="    if a.get('secret_awakenings'):\n        return None"
    assert awake.count(old)==1
    awake=awake.replace(old,"    prior=a.get('secret_awakenings',[])\n    if len(prior)>=2 or any(e['year']==year for e in prior):\n        return None")
    old="    options = candidates(a, age, peak)"
    assert awake.count(old)==1
    awake=awake.replace(old,old+"\n    if prior:\n        basic=prior[0]['kind'] in ('skill_breakthrough','potential_breakthrough')\n        options=[o for o in options if (o[1] is None)==basic]")
    bundle['awakening.py']=awake

# Research isolation: turning-point accept/decline UI not yet moved to pre-market.
# Suppress optional annual turning points in every arm; awakening stays active.
sys.path.insert(0,str(root))
sys.path.insert(1,str(architecture))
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
from player_store import ROSTER_LEAGUES,Player
from simulation_lab import advance_season
from browser_bridge import Bridge,current_players
from latent import attributes
from positioning import catching
seed=int(os.environ['ASR_SEED'])
gm.RESEARCH_MODE=(.54,2.4,.30)
variant='bat5-pitch4-height'
secondary_model=os.environ.get('ASR_SECONDARY','personal3')
balance=os.environ.get('ASR_BALANCE','coherent')
tail=os.environ.get('ASR_TAIL','joint' if balance=='coherent' else 'reference')
assert balance in ('reference','redistribute','coherent')
assert tail in ('reference','relaxed','expansion','joint','wide')
assert secondary_model in ('baseline','personal3','personal_soft3','extended')
menus = os.environ.get('ASR_MENU','adaptive')
assert menus in ('adaptive','first','last')
restore_each_year = os.environ.get('ASR_RESUME','0') == '1'
continue_career = os.environ.get('ASR_CONTINUE','0') == '1'
pause_after = int(os.environ.get('ASR_PAUSE_DAY','7'))
teams = int(os.environ.get('ASR_TEAMS','12'))
games = tuple(map(int,os.environ.get('ASR_GAMES','143,120').split(',')))
roles = tuple(os.environ.get('ASR_ROLES','B,P').split(','))
assert teams>=2 and teams%2==0 and len(games)==2 and min(games)>pause_after>=1
assert roles and set(roles)<= {'B','P'}

# Architecture channel offsets must use the same rating transform as G.
import inspect
from match_model import ratings
import textwrap
ns=dict(ar.__dict__)
exec(textwrap.dedent(inspect.getsource(ar.Study.channels)).replace(',role,0)',',role,2)'),ns)
ar.Study.channels=ns['channels']
assert variant in ar.VARIANTS and 'pitchcraft' not in variant_inputs('P',variant)
class PersistentStudy(ar.Study):
    @lru_cache(maxsize=16384)
    def projected(self, skill,role,pid,spread):
        return generate_variant(skill,role,self.seed,pid,spread,self.system)

    def native(self,a,role):
        return self.projected(tuple(a['skill']),role,a['id'],self.spread)

    def profile(self,a,role):
        # Store primitive *increments* in the serialized player, not
        # a process cache. Base legacy natural growth is projected once.
        base=self.native(a,role).copy()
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
        raw=self.projected(tuple(a['talent']),role,a['id'],self.spread)
        if balance!='coherent':return raw
        neutral=self.projected(tuple(a['talent']),role,a['id'],0)
        # High-end contrast attenuation at generation/ceiling only.
        # No universal 100 clamp: rare native talent can still exceed it.
        attenuation={k:max(.15,min(1,(100-neutral[k])/25)) for k in raw}
        # Wide keeps the generated ceiling contrast. It changes no draw,
        # readiness, practice dose, reserve, or frequency of an event.
        blend=1. if tail=='wide' else .5 if tail in ('relaxed','joint') else 0.
        extra=a.get('research_primitive_expansion',{})
        return {k:neutral[k]+(v-neutral[k])*(attenuation[k]+blend*(1-attenuation[k]))+extra.get(k,0.) for k,v in raw.items()}
    def sync(self,a,role):
        values=self.profile(a,role)
        native=self.native(a,role).copy()
        a['research_primitive_state']=dict(values={k:values[k] for k in native},native=native)
        return values
for role in roles:
    ar._study=study=PersistentStudy(seed,variant)
    counts=collections.Counter()
    recruits=[]
    native=integrated.depth_practice
    native_plan=dd.default_plan
    lifetime={}
    def apply_growth(p,gains):
        ability=p.ability
        if balance=='coherent':
            state=ability['research_primitive_state']['values']
        else:
            state=ability.setdefault('research_asr_delta',dict.fromkeys(variant_inputs(p.role,variant),0.))
        return commit_primary(state,gains)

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
        if tail in ('expansion','joint','wide'):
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
        age=a['age']
        events=original_develop(p,*args,**kwargs)
        assert a['age']==age+1
        counts['annual_developed']+=1
        if balance=='coherent':study.sync(p.ability,p.role)
        observe_tail(p)
        return events
    menu_weights={r:[allocate(r,k,1,variant=variant)['primary'] for k in PRACTICE[r]] for r in PRACTICE}
    def choose_menu(p):
        # 4th menu is selected via the existing physical menu token.
        a=p.ability
        visible=study.profile(a,p.role)
        weights=menu_weights[p.role]
        j={'first':0,'last':3}.get(menus) if p.id==focus_id else None
        if j is None:j=max(range(4),key=lambda i:sum(v*(100-visible[k]) for k,v in weights[i].items()))
        return j
    def plan(p):
        j=choose_menu(p)
        score=dd.fatigue_score(p.role,p.fatigue)
        level='light' if score>=40 or p.league=='first' else 'high' if score<15 and p.ability['age']<27 else 'normal'
        return (dd.CORE[p.role][j] if j<3 else dd.PHYSICAL[p.role][0]),level
    def practice(p,axis,level,day,season_days,**kwargs):
        independent=kwargs.get('independent',False)
        a=p.ability;year=2027+day//365
        score=dd.fatigue_score(p.role,p.fatigue)
        if max(p.injured_until,p.rest_until)>day or score>=80:
            counts['health_blocks']+=1
            return False
        ledger=a.get('development_practice',{})
        used=ledger.get('used',0) if ledger.get('year')==year else 0.
        target,load=dd.LEVELS[level]
        fatigue=1-min(.70,score/100)
        eff=(.65+.7*attributes(a)['learning']/100)*traits.absorption(a)
        if a['age']>=a['peak']:eff*=.55*max(.20,1-max(0,a['age']-29)/20)
        earned=target*3*eff*fatigue/season_days
        budget=min(max(0,dd.ANNUAL_LIMIT-used),earned)
        counts['annual_limit_unavailable']+=earned-budget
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
        if tail in ('expansion','joint','wide') and out['unspent_primary']>1e-9 and a['age']<a['peak']:
            ledger2=a.setdefault('research_blocked_exposure',{})
            weights=allocate(p.role,menu,1,variant=variant)['primary']
            for k,w in weights.items():
                ledger2[k]=ledger2.get(k,0)+out['unspent_primary']*w
            counts['blocked_exposure']+=out['unspent_primary']
        counts['allocation_recovered']+=initial_unused-out['unspent_primary']
        true_room_unused=max(0,budget-fsum(room.values()))
        counts['true_room_unused']+=true_room_unused
        counts['allocation_unused']+=max(0,out['unspent_primary']-true_room_unused)
        applied=apply_growth(p,out['primary'])
        observe_tail(p)
        assert abs(applied+out['unspent_primary']-budget)<1e-8
        use_budget(a,year,applied,dd.ANNUAL_LIMIT)
        secondary=0.
        # Physical/latent benefit follows the completed session even when
        # the ordinary primary allowance has already been spent.
        secondary_plan=allocate(p.role,menu,earned,variant=variant)['secondary']
        if secondary_model=='extended':
            for key, coefficient in SECONDARIES.get((p.role,j),{}).items():
                secondary_plan[key] = earned*coefficient
        for k,v in secondary_plan.items():
            if k=='aptitude' and a.get('pos') not in a.get('apt',{}):
                continue
            key = a['pos'] if k=='aptitude' else k
            row = attributes(a) if k in ('learning','adaptation','innovation') else a['apt'] if k=='aptitude' else a
            if k=='catching':catching(a)
            old=row[key];caps2=a.setdefault('research_secondary_caps',{})
            cap_key=f'aptitude:{key}' if k=='aptitude' else k
            if secondary_model=='baseline':
                cap=caps2.setdefault(cap_key,min(100,old+8));raw=v
            else:
                cap=caps2.setdefault(cap_key,min(3,old+.25) if k=='dur' else min(110,old+Random(f'asr-secondary:{seed}:{p.id}:{cap_key}').uniform(8,35)))
                raw=v*3
                if secondary_model=='personal_soft3':raw*=min(1,max(0,cap-old)/15)
            gain=max(0,min(raw,cap-old))
            counts['secondary_raw_'+k]+=v*(1 if secondary_model=='baseline' else 3)
            counts['secondary_applied_'+k]+=gain
            row[key]+=gain;secondary+=gain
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
        highwater=state.get('research_rookie_highwater',0)
        def stable_fill(store,*args,**kwargs):
            if highwater<=max(store.players):
                return fill(store,*args,**kwargs)
            store.players[highwater]=Player(highwater,'B',{},-1,'retired')
            try:
                return fill(store,*args,**kwargs)
            finally:
                del store.players[highwater]
        with patch.object(career,'fill_rookie',stable_fill):
            result=original_finish(state,pid)
        roster={p['id'] for p in current_players(result)}
        signed=result['economy']['active']
        used={c['id'] for e in recruits for c in e['candidates']}
        this_year=[c['id'] for e in local for c in e['candidates']]
        assert len(set(this_year))==len(this_year) and not (used & set(this_year))
        result['research_rookie_highwater']=max([highwater,*this_year])
        for row in local:
            assert row['winner'] in roster and str(row['winner']) in signed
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
        year=2027+day//365
        ledger=a.get('development_practice',{})
        used=ledger['used'] if ledger.get('year')==year else 0.
        gain=max(0,min(raw,caps[k]-values[k],(teacher[k]-values[k])*.15,dd.ANNUAL_LIMIT-used))
        apply_growth(p,{k:gain})
        use_budget(a,year,gain,dd.ANNUAL_LIMIT)
        entry['gain']=gain;entry['primitive']=k
        yr=str(day//365);a['mentor_budget'][yr]-=raw-gain
        counts['mentor_gain']+=gain
        counts['mentor_blocked']+=raw-gain
        observe_tail(p)
    b=Bridge();rows=[]
    with patch('integrated.depth_practice',practice),patch('integrated.default_plan',plan),patch('browser_bridge.finish',finish),patch('traits.EVENTS',{}),patch('traits.develop',develop),patch('integrated.session',mentor),patch('independent.develop',practice),patch('awakening.awaken',awaken):
        b.step(dict(op='new',seed=seed,role=role,teams=teams,games=games,update6_model=1,match_model=2,development_depth=1,experience_focus=1,economy_policy=3,valuation_policy=1))
        focus_id=b.state['focus']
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
        if pupil.league!='farm' or not teacher:raise AssertionError('mentor fixture unavailable')
        pupil.ability['skill']=[40.]*3
        pupil.ability['talent']=[85.]*3
        teacher.ability['skill']=[80.]*3
        attributes(pupil.ability).update(learning=95,innovation=95)
        for day in range(0,365,7):
            pupil.fatigue=teacher.fatigue=0
            mentor(pupil,teacher,day,seed)
        assert counts['mentor_attempts']>prior_counts['mentor_attempts']
        assert counts['mentor_gain']>prior_counts['mentor_gain']
        assert sum(e['gain'] for e in pupil.ability['mentor_history'])==pupil.ability['development_practice']['used']
        assert all(e['gain']>=0 for e in pupil.ability['mentor_history'])
        unsigned=copy.deepcopy(pupil);unsigned.league='unsigned'
        unsigned.fatigue=0;unsigned.injured_until=unsigned.rest_until=0
        independent_before = study.profile(unsigned.ability,role)
        ind.practice(unsigned,dd.CORE[role][0],0,seed,depth=1,season_days=143)
        assert unsigned.ability['independent_progress'][dd.CORE[role][0]]==1
        assert study.profile(unsigned.ability,role)!=independent_before
        assert counts['independent_sessions']==prior_counts['independent_sessions']+1
        # Real box-score observations produce a nonzero experience weight.
        learner=copy.deepcopy(pupil);learner.fatigue=0
        learner.ability['age']=min(learner.ability['age'],learner.ability['peak']-1)
        learner.ability.pop('development_practice',None)
        at_limit=copy.deepcopy(learner)
        at_limit.ability['development_practice']=dict(year=2027,used=dd.ANNUAL_LIMIT)
        at_limit.ability.pop('research_secondary_caps',None)
        before=study.profile(at_limit.ability,role)
        extra_before=counts['secondary']
        assert practice(at_limit,0,'normal',1,143)
        assert study.profile(at_limit.ability,role)==before
        assert counts['secondary']>extra_before
        assert at_limit.ability['development_practice']['used']==dd.ANNUAL_LIMIT
        dd.observe_week(learner,{'K':12,'1B':8,'OUT':10},0)
        assert practice(learner,0,'normal',1,143)
        assert counts['match_learning_exposure']>prior_counts['match_learning_exposure']
        awakened=copy.deepcopy(pupil)
        awakened.ability['skill']=[60.]*3
        awakened.ability['talent']=[80.]*3
        awakened.ability['age']=23
        awakened.ability['traits']['potential']='normal'
        awakened.ability.pop('secret_awakenings',None)
        awakened.ability.pop('research_primitive_state',None)
        attributes(awakened.ability).update(learning=50,innovation=0,adaptation=0)
        for trial_year in range(2027,2127):
            basic=awaken(awakened,trial_year,23,30,world_seed=seed)
            if basic:break
        assert basic and basic['secret']['kind'] in ('skill_breakthrough','potential_breakthrough')
        if os.environ.get('ASR_AWAKENING','free_order')=='free_order':
            attributes(awakened.ability).update(learning=95,innovation=95)
            assert awaken(awakened,trial_year,23,30,world_seed=seed) is None
            special=None
            for later in range(trial_year+1,trial_year+101):
                special=awaken(awakened,later,24,30,world_seed=seed)
                if special:break
            assert special and special['secret']['kind'] not in ('skill_breakthrough','potential_breakthrough')
            assert len(awakened.ability['secret_awakenings'])==2
            assert awaken(awakened,later+1,25,30,world_seed=seed) is None
        probe=Bridge()
        probe.state=copy.deepcopy(b.state)
        team={p['id']:p for p in current_players(probe.state)}
        focus=team[focus_id]
        peer=next(p for p in team.values() if p['club']==focus['club'] and p['role']==role and p['id']!=focus_id)
        focus['ability']['skill']=[40.]*3
        focus['ability']['talent']=[85.]*3
        peer['ability']['skill']=[80.]*3
        probe._act(dict(op='mentor',partner=peer['id']),False)
        attempts_before=counts['mentor_attempts']
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()):
            probe.step(dict(op='advance',days=7))
        assert counts['mentor_attempts']>attempts_before
        print(json.dumps(dict(route_probe=True,seed=seed,role=role,tail=tail,
            mentor_attempts=counts['mentor_attempts']-prior_counts['mentor_attempts'],
            mentor_in_match_loop=counts['mentor_attempts']-attempts_before,
            mentor_gain=counts['mentor_gain']-prior_counts['mentor_gain'],independent_sessions=1,
            additive_at_primary_limit=True,
            basic=basic['secret']['kind'],
            special=special['secret']['kind'] if os.environ.get('ASR_AWAKENING','free_order')=='free_order' else None,
            match_exposure=counts['match_learning_exposure']-prior_counts['match_learning_exposure'])),flush=True)
        counts.clear();counts.update(prior_counts)
        lifetime.clear();lifetime.update(prior_tail)
        for _ in range(int(os.environ.get('ASR_YEARS','8'))):
            study.projected.cache_clear()
            year=b.state['next_year']
            p=next(p for p in current_players(b.state) if p['id']==b.state['focus'])
            if p['league'] in ('first','farm'):
                b.step(dict(op='season_training',plan=plan(Player(**p))[0]))
            if p['league']=='unsigned':
                b.state['independent_plan']=plan(Player(**p))[0]
            start=len(b.state['events'])
            with redirect_stdout(StringIO()):
                b.step(dict(op='advance',days=pause_after))
            if restore_each_year:
                restored_bridge=Bridge()
                restored_bridge.restore({'auto':json.dumps(b.state)},present=False)
                assert checkpoint_hash(restored_bridge.state)==checkpoint_hash(b.state)
                b=restored_bridge
            def observe_market(state):
                prepared=state['offseason']
                ids=set(prepared['research_settlement']['ids'])
                rows=prepared['result']['players']
                assert ids=={p['id'] for p in rows if p['league']!='retired'}
                exits={int(pid) for pid in prepared['market']['exits']}
                assert exits <= ids
                counts['pre_market_settled']+=len(ids)
                counts['pre_market_settled_exits']+=len(exits)
                counts['match_or_practice_injured_at_close']+=sum(
                    p['injured_until']>(state['next_year']-2027)*365+max(state['games']) for p in rows
                    if p['league'] in ROSTER_LEAGUES)
                counts['renewal_quotes_retained']+=sum(
                    key==value and prepared['market']['rights'].get(key)=='reserve'
                    for key,value in prepared['market']['signed'].items())
                if restore_each_year:
                    restored_bridge=Bridge()
                    restored_bridge.restore({'auto':json.dumps(state)},present=False)
                    assert checkpoint_hash(restored_bridge.state)==checkpoint_hash(state)
                    b.state=restored_bridge.state
                if continue_career and not any(e.get('event')=='market_continue' for e in state['events']):
                    from offseason import market_pending
                    from contract_market import can_continue
                    if market_pending(b.state) and can_continue(b.state,b.state['offseason']['market']):
                        b.step(dict(op='market_decision',decision='continue'))
            with redirect_stdout(StringIO()):
                advance_season(b,b.step,observe_market=observe_market)
            if restore_each_year:
                restored_bridge=Bridge()
                restored_bridge.restore({'auto':json.dumps(b.state)},present=False)
                b=restored_bridge
            active=[p for p in current_players(b.state) if p['league'] in ('first','farm')]
            assert len(active)==b.state['teams']*52
            for p in current_players(b.state):observe_tail(Player(**p))
            assert abs(counts['requested']-counts['primary']-counts['unused'])<1e-5
            raw=json.dumps(b.state,sort_keys=True)
            restored=json.loads(raw)
            assert [study.core(p['ability'],p['role']) for p in current_players(restored)]==[study.core(p['ability'],p['role']) for p in current_players(b.state)]
            ages=sorted(p['ability']['age'] for p in active)
            chosen=next(p for p in current_players(b.state) if p['id']==focus_id)
            band=collections.defaultdict(list)
            for q in active:
                band[q['role'],q['ability']['age']//5*5].append(mean(study.core(q['ability'],q['role'])))
            rows.append(dict(year=year,state_hash=checkpoint_hash(b.state),age=dict(mean=mean(ages),p10=ages[len(ages)//10],p90=ages[len(ages)*9//10]),
                economy=dict(active=len(b.state['economy']['active']),dead=len(b.state['economy']['dead'])),
                focus=dict(league=chosen['league'],age=chosen['ability']['age'],axes=study.profile(chosen['ability'],role),
                           first=chosen['records'].get(f'{year}:first',{})),
                age_curve={f'{r}:{a}':dict(n=len(v),mean=mean(v)) for (r,a),v in band.items()},
                secondary_means={k:mean(vals) for k in ('speed','arm','stamina','field','catching','quick','dur','recovery','learning','adaptation','innovation') if (vals:=[p['ability'].get('latent',{}).get(k,p['ability'].get(k)) for p in active if p['ability'].get('latent',{}).get(k,p['ability'].get(k)) is not None])},means={r:mean(mean(study.core(p['ability'],r)) for p in active if p['role']==r) for r in ('B','P')},events=collections.Counter(e['event'] for e in b.state['events'][start:]),league=b.state['history'][-1]['leagues']['first']))
    print(json.dumps(dict(seed=seed,role=role,variant=variant,secondary_model=secondary_model,balance=balance,tail=tail,lifetime_n=len(lifetime),lifetime_max=max(lifetime.values()),lifetime_tail={str(t):sum(v>t for v in lifetime.values()) for t in (90,100,110,120)},lifetime_ge120=sum(v>=120 for v in lifetime.values()),menus=menus,counters=counts,recruits=len(recruits),seasons=rows)))
