"""Research-only paired ASR experiments with transient instrumentation."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ability_match_audit import POSITIONS, PITCH_SLOTS, exchange

DEFENSE = {
    'base': (), 'range': ('field',), 'fit': ('aptitude',),
    'catch': ('catching',), 'arm': ('arm',), 'range_fit': ('field','aptitude'),
    'catch_arm': ('catching','arm'), 'all': ('field','aptitude','catching','arm'),
}
PITCH = ('base','stamina','control','suppression','strikeout','quickness')
PA = ('1B','2B','3B','HR','BB','K','OUT','DP','ROE','SF')


def replace(source, anchor, substitute):
    if source.count(anchor)!=1:
        raise ValueError(f'Unexpected engine anchor: {anchor}')
    return source.replace(anchor,substitute)


def instrument(bundle, root):
    """Hooks receive primitive evidence and never draw randomness."""
    match=bundle['match.py']
    # A changed production predicate must be reviewed before the auditor
    # assigns cause labels. Never replace a partially matching condition.
    closer="(inning>=8 and outs==0 and 0<st['lead']<=3 and j!=d['closer'] and d['closer'] not in st['used'] and eligible(d,'P',d['closer'],day) and d['load'][d['closer']]<2.5)"
    limit="(bf>=limit and (outs==0 or bf>=limit+4))"
    runs="(j<ns and st['allowed']>=5)"
    decision=f"   if {closer} or {limit} or {runs}:"
    traced=(f"   closer_call={closer}\n   limit_call={limit}\n   runs_call={runs}\n"
            "   if closer_call or limit_call or runs_call:")
    match=replace(match,decision,traced)
    match=replace(match,"     st['exit'][j]=st['lead']-runs;", """     _asr_trace('exit',d,j,day,inning,bf,d['load'][j],limit,
                ('closer' if closer_call else 'limit' if limit_call else 'runs'),
                d['P'][j]['O']-st['initial_outs'][j])
     st['exit'][j]=st['lead']-runs;""")
    match=replace(match,"   if outs==2 and i in", """   if _asr_no_match_fatigue(d,j):f=0.
   if outs==2 and i in""")
    match=replace(match,";return dict(starter=j", """;_asr_trace('start',t,j,day,0,0,t['load'][j],None,None,0);return dict(starter=j""")
    match=replace(match,"d['pg'][j]+=1;st.update(j=j,bf=0,allowed=0)", """d['pg'][j]+=1;_asr_trace('relief',d,j,day,inning,0,d['load'][j],None,None,0);st.update(j=j,bf=0,allowed=0)""")
    bundle['match.py']=match+"\n_asr_trace=lambda *args: None\n_asr_no_match_fatigue=lambda *args: False\n"
    integrated=bundle['integrated.py']
    integrated=replace(integrated,"     t['field'][j]=defensive_rating(a,5,f)",
        "     t['field'][j]=defensive_rating(a,5,_asr_range(a,f))")
    bundle['integrated.py']=integrated+"\n_asr_range=lambda a,f: f\n"
    for name, source in bundle.items():
        if Path(name).name!=name or not name.endswith('.py'):
            raise ValueError(f'invalid module {name}')
        (root/name).write_text(source)


def setup(seed, context, teams, games):
    import integrated
    params=dict(seed=seed,world_seed=seed,teams=teams,games=games,
                foundation_policy=1,match_model=0,day_zero_rules=True)
    with redirect_stdout(StringIO()):
        initial=integrated.run(**params,stop_day=0)
    role='B' if context in POSITIONS else 'P'
    roster=initial['rosters']['first'][0][role]
    slot=POSITIONS.index(context) if role=='B' else PITCH_SLOTS[context]
    return params, initial, role, roster[slot]


def trial(params, initial, role, pid, context, arm, rules, level):
    import integrated
    import match
    from awards import evaluate
    from player_store import Player

    frame=deepcopy(initial)
    target=next(p for p in frame['players'] if p['id']==pid)['ability']
    base=level
    if rules.get('profile')=='phase1':
        # ASR 1 changed stamina alone and gave slot 12 the save-trial preference.
        exchange(target,'stamina',context,base)
        closer=frame['rosters']['first'][0]['P'][PITCH_SLOTS['closer']]
        next(p for p in frame['players'] if p['id']==closer)['ability']['event_tactic'] = dict(
            kind='save_trial',until=max(params['games'])+1)
    else:
        for axis in ('field','aptitude','catching','arm') if role=='B' else PITCH[1:]:
            exchange(target,axis,context,base)
    raised=DEFENSE[arm] if role=='B' else () if arm=='base' else (arm,)
    for axis in raised:
        exchange(target,axis,context,base+20)
    observations=defaultdict(Counter)
    outings=[]
    slots={}
    prev={}
    games=defaultdict(list)
    club_runs=Counter()
    tier_iter=iter(('first','farm'))

    def observer(**kwargs):
        tier=next(tier_iter)
        daily=kwargs['daily']
        lookup=None
        ra_before=0

        def callback(day, teams, lineup):
            nonlocal lookup, ra_before
            daily(day,teams,lineup)
            ra_before=teams[0]['RA']
            lookup=None
            for club,roster in enumerate(lineup):
                t=teams[club]
                slots.pop(id(t),None)
                slot=next((j for j,a in enumerate(roster[role]) if a['id']==pid),None)
                if slot is None:
                    continue
                slots[id(t)]=tier,slot
                gkey='bg' if role=='B' else 'pg'
                load=t['load'][slot] if role=='P' else None
                lookup=club,slot,t[gkey][slot],Counter(t[role][slot]),t['RA'],load
                if role=='P':
                    if rules.get('reset'):
                        t['load'][slot]=0.
                    if rules['usage']=='trial':
                        if context=='starter' and slot<6 and day%6==0:
                            t['trial_starter']=slot
                        elif context=='closer' and slot>=6:
                            t['closer']=slot
                        elif context in ('long','middle') and slot>=6:
                            t['trial_reliever']=slot

        steps=match.season_steps(**dict(kwargs,daily=callback))
        while True:
            try:
                day, teams=next(steps)
            except StopIteration as end:
                return end.value
            club_runs[tier]+=teams[0]['RA']-ra_before
            if lookup:
                club,slot,started,old,against,before_recovery=lookup
                t=teams[club]
                gkey='bg' if role=='B' else 'pg'
                if t[gkey][slot]>started:
                    delta=Counter(t[role][slot])-old
                    if role=='B':
                        position=POSITIONS[t['line'].index(slot)]
                        o=observations[tier,position]
                        o['games']+=1
                        o['club_runs_allowed']+=t['RA']-against
                        for key in ('FCH','FO','FXO','FCE','FTE'):
                            o[key]+=delta[key]
                    else:
                        gap=day-prev[tier] if tier in prev else None
                        prev[tier]=day
                        games[tier].append(dict(day=day,days_since_previous=gap,starter=bool(delta['GS']),
                            outs=delta['O'],runs=delta['R'],earned=delta['ER'],
                            pre_recovery_load=before_recovery,end_load=t['load'][slot],
                            batters=sum(delta[key] for key in PA), steals=delta['SB'],caught=delta['CS'],
                            walks=delta['BB'],strikeouts=delta['K'],homers=delta['HR']))
            yield day,teams

    def trace(event,team,slot,day,inning,bf,load,limit,reason,outs):
        assigned=slots.get(id(team))
        if assigned and assigned[1]==slot and role=='P':
            outings.append(dict(event=event,tier=assigned[0],day=day,inning=inning+1,
                               bf=bf,load=load,limit=limit,reason=reason,outs=outs))

    def effective_range(a,fit):
        if rules.get('field')=='blend':
            return .5*(a['field']+fit)
        if rules.get('field')=='range':
            return a['field']
        return fit

    with (patch.object(integrated,'season_steps',observer),patch.object(match,'_asr_trace',trace,create=True),
          patch.object(match,'_asr_no_match_fatigue',lambda t,j: rules.get('mute',False) and
                       (assigned:=slots.get(id(t))) is not None and assigned[1]==j,create=True),
          patch.object(integrated,'_asr_range',effective_range,create=True),redirect_stdout(StringIO())):
        result=integrated.run(**params,resume=frame,focus=pid)
    players=[Player(**p) for p in result['players']]
    selected=next(p for p in players if p.id==pid)
    war=evaluate(players,2027,params['games'][0],result['standings'],result['field_runs'],valuation_policy=1)['war']
    record=selected.records.get('2027:first',{})
    outcome=dict(first=record,farm=selected.records.get('2027:farm',{}),first_war=war.get(pid,0.),
                 club_runs_allowed=dict(club_runs),
                 league=result['leagues'], promotions=result['events'])
    if role=='B':
        # Preserve batting and pitching ledgers, removing only fielding credit.
        for p in players:
            if p.role=='B':
                line=p.records.get('2027:first',{})
                line.pop('FCH',None)
        no_field=evaluate(players,2027,params['games'][0],result['standings'],valuation_policy=1)['war']
        proxy=evaluate(players,2027,params['games'][0],result['standings'],result['field_runs'],valuation_policy=1)['war']
        outcome.update(defense_war=war.get(pid,0.)-no_field.get(pid,0.),
                       position_proxy_war=proxy.get(pid,0.)-no_field.get(pid,0.),
                       positions=[dict(tier=t,position=p,**r) for (t,p),r in sorted(observations.items())])
    else:
        outcome.update(games=dict(games),outing_trace=outings)
    return outcome


def execute(args):
    scenarios=[]
    for seed in args.seeds:
        for context in args.contexts:
            params, initial, role, pid=setup(seed,context,args.teams,(args.games,args.farm_games))
            if role=='B':
                experiments=[(dict(field=f),arm) for f in ('current','blend','range') for arm in DEFENSE
                             if f!='range' or arm in ('base','range','fit','range_fit')]
            elif args.kind=='pitch':
                experiments=[(dict(usage=u),a) for u in ('natural','trial') for a in PITCH]
            else:
                # Cross stamina with exclusions of the carryover and within-game penalty.
                experiments=[(dict(usage='natural',reset=r,mute=m,**({'profile':'phase1'} if args.profile=='phase1' else {})),a)
                             for r in (False,True) for m in (False,True) for a in ('base','stamina')]
            for rules,arm in experiments:
                outcome=trial(params,initial,role,pid,context,arm,rules,args.level)
                scenarios.append(dict(seed=seed,context=context,pid=pid,rules=rules,arm=arm,outcome=outcome))
    return scenarios


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',default='3b2048c')
    p.add_argument('--kind',choices=('defense','pitch','fatigue'),required=True)
    p.add_argument('--contexts',nargs='+')
    p.add_argument('--profile',choices=('balanced','phase1'),default='balanced',
                   help='fatigue-only replay of the prior audit fixture and save-trial preference')
    p.add_argument('--seeds',type=int,nargs='+',default=(9571,9572))
    p.add_argument('--teams',type=int,default=12)
    p.add_argument('--games',type=int,default=143)
    p.add_argument('--farm-games',type=int,default=120)
    p.add_argument('--level',type=int,default=50)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    possible=POSITIONS[:-1] if a.kind=='defense' else tuple(PITCH_SLOTS)
    a.contexts=a.contexts or possible
    if (any(x not in possible for x in a.contexts) or len(set(a.contexts))!=len(a.contexts)
        or len(set(a.seeds))!=len(a.seeds) or a.teams<2 or a.teams%2 or min(a.games,a.farm_games)<1
        or not 0<=a.level<=80):
        p.error('invalid context, duplicated condition, time or level')
    if a.profile=='phase1' and (a.kind!='fatigue' or a.contexts!=['starter']):
        p.error('the phase1 fixture requires --kind fatigue --contexts starter')
    rev=subprocess.check_output(['git','rev-parse','--verify','--end-of-options',a.revision+'^{commit}'],text=True).strip()
    raw=subprocess.check_output(['git','show',f'{rev}:engine_bundle.json'])
    with TemporaryDirectory() as work:
        instrument(json.loads(raw),Path(work))
        sys.path.insert(0,work)
        rows=execute(a)
    config={k:v for k,v in vars(a).items() if k!='output'}
    config.update(revision=rev,bundle_sha256=sha256(raw).hexdigest())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(dict(config=config,rows=rows),ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')


if __name__=='__main__':
    main()
