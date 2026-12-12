"""Compare ASR ability systems in a pinned, disposable copy of r12m."""
import argparse
from collections import Counter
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

from ability_match_audit import metrics, observe_match, POSITIONS, PITCH_SLOTS
from asr_phase2_audit import replace
from asr_phase3_model import BATTING, FIELDING, PITCHING, field_input, initial_profile, project, validate_overrides


PIN = '3b2048ca5a626f8d6cc64ed3ad0009ff886d9803'
CASES = {
    'legacy': ('legacy','legacy','legacy'),
    'b-compact': ('compact','legacy','legacy'),
    'b-split': ('split','legacy','legacy'),
    'p-compact': ('legacy','compact','legacy'),
    'p-split': ('legacy','split','legacy'),
    'defense-blend': ('legacy','legacy','blend'),
    'defense-realization': ('legacy','legacy','realization'),
    'combined': ('split','split','realization'),
}


def extract(raw, root, instrument=True):
    modules=json.loads(raw)
    if instrument:
        integrated=modules['integrated.py']
        for old,new in (
            ("ratings(effective(a),'B',match_model)", "ratings(effective(_asr_profile(a,'B')),'B',match_model)"),
            ('       values=effective(a)', "       values=effective(_asr_profile(a,'P'))"),
            ("     t['field'][j]=defensive_rating(a,5,f)", "     t['field'][j]=defensive_rating(a,5,_asr_field(a['field'],f))"),
        ):
            integrated=replace(integrated,old,new)
        modules['integrated.py']=integrated+"\n_asr_profile=lambda a,role: a\n_asr_field=lambda field,fit: fit\n"
    for name,source in modules.items():
        if Path(name).name!=name or not name.endswith('.py'):
            raise ValueError(f'invalid module {name}')
        (root/name).write_text(source)


def simulate(seed, context, cases, games, teams, overrides, no_shims=False, exposure='natural'):
    import integrated
    from awards import evaluate
    from checkpoint import new
    from contracts import initialize
    from player_store import Player

    role='B' if context in POSITIONS else 'P'
    slot=POSITIONS.index(context) if role=='B' else PITCH_SLOTS[context]
    params=dict(seed=seed,world_seed=seed,teams=teams,games=games,foundation_policy=1,
                match_model=0,day_zero_rules=True)
    with redirect_stdout(StringIO()):
        before=integrated.run(**params,stop_day=0)
    pid=before['rosters']['first'][0][role][slot]
    target=next(p for p in before['players'] if p['id']==pid)['ability']
    state=new(seed,teams,games,foundation_policy=1)
    state.update(focus=pid,economy_policy=2,valuation_policy=1,career_reentry=1,market_evidence=1)
    state['economy']=initialize(state,[Player(**r) for r in before['players']])
    for case in cases:
        bat,pitch,defense=CASES.get(case,case)
        model=bat if role=='B' else pitch
        explicit=overrides.get(role,{}).get(model,{})
        def convert(a, side):
            selected=explicit if a['id']==pid and side==role else None
            return project(a,side,bat if side=='B' else pitch,selected)
        rolls={tier:Counter() for tier in ('first','farm')}
        with (patch.object(integrated,'_asr_profile',convert,create=no_shims),
              patch.object(integrated,'_asr_field',lambda field,fit:field_input(field,fit,defense),create=no_shims),
              patch.object(integrated,'season_steps',observe_match(pid,rolls,exposure,context)),
              redirect_stdout(StringIO())):
            result=integrated.run(**params,resume=deepcopy(before),focus=pid)
        players=[Player(**row) for row in result['players']]
        awards=evaluate(players,2027,games[0],result['standings'],result['field_runs'],valuation_policy=1)
        payload=metrics(next(p for p in players if p.id==pid),result,awards,rolls,
                        dict(games=games[0]),state)
        # Snapshot identity includes rosters, records, moves and end-of-season data.
        signature=sha256(json.dumps(result,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        yield dict(seed=seed,context=context,case=case,system=dict(B=bat,P=pitch,defense=defense),
                   player=pid,legacy_core=target['skill'],research_axes=initial_profile(target,role,model),
                   overrides=explicit,projected=project(target,role,model,explicit)['skill'],
                   result_sha256=signature,**payload)


def run(args):
    sha=subprocess.check_output(['git','rev-parse','--verify','--end-of-options',args.revision+'^{commit}'],text=True).strip()
    raw=subprocess.check_output(['git','show',f'{sha}:engine_bundle.json'])
    overrides=json.loads(args.profiles.read_text()) if args.profiles else {}
    if not isinstance(overrides,dict) or set(overrides)-{'B','P'}:
        raise ValueError('profile must map B or P to model names')
    for role,rules in overrides.items():
        if not isinstance(rules,dict) or set(rules)-(BATTING if role=='B' else PITCHING).keys():
            raise ValueError(f'invalid models for {role}')
        for model,values in rules.items():
            validate_overrides(role,model,values)
    cases=list(args.cases)
    if args.system:
        bat,pitch,defense=args.system
        if bat not in BATTING or pitch not in PITCHING or defense not in FIELDING:
            raise ValueError('invalid explicit system')
        cases.append(tuple(args.system))
    if args.pristine and (overrides or cases!=['legacy']):
        raise ValueError('--pristine requires legacy and no overrides')
    with TemporaryDirectory() as work:
        extract(raw,Path(work),not args.pristine)
        sys.path.insert(0,work)
        rows=[row for seed in args.seeds for context in args.contexts
              for row in simulate(seed,context,cases,(args.games,args.farm_games),
                                  args.teams,overrides,args.pristine,args.exposure)]
    payload=dict(config=dict(revision=sha,bundle_sha256=sha256(raw).hexdigest(),teams=args.teams,
        first_games=args.games,farm_games=args.farm_games,seeds=args.seeds,contexts=args.contexts,
        cases=cases,exposure=args.exposure,pristine=args.pristine),rows=rows)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',default=PIN)
    parser.add_argument('--cases',choices=tuple(CASES),nargs='+',default=['legacy'])
    parser.add_argument('--system',nargs=3,metavar=('B','P','DEFENSE'))
    parser.add_argument('--seeds',nargs='+',type=int,default=[9671,9672])
    parser.add_argument('--contexts',choices=(*POSITIONS,*PITCH_SLOTS),nargs='+',default=['SS','starter'])
    parser.add_argument('--teams',type=int,default=4)
    parser.add_argument('--games',type=int,default=36)
    parser.add_argument('--farm-games',type=int,default=30)
    parser.add_argument('--profiles',type=Path)
    parser.add_argument('--pristine',action='store_true')
    parser.add_argument('--exposure',choices=('natural','trial'),default='natural',
                        help='trial prioritizes the long or middle pitcher from existing relief choices')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.teams<2 or args.teams%2 or min(args.games,args.farm_games)<1:
        parser.error('need an even number of clubs and positive schedules')
    if any(len(x)!=len(set(x)) for x in (args.seeds,args.contexts,args.cases)):
        parser.error('seed, context and case lists must be unique')
    try:
        run(args)
    except ValueError as error:
        parser.error(str(error))
