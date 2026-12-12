"""Run fixed PA and multiyear natural comparisons in a disposable product engine."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from math import fsum, isfinite
from pathlib import Path
from random import Random
from statistics import mean, pstdev
import subprocess
import sys
from tempfile import TemporaryDirectory

from asr_architecture import AXES, PRACTICE, allocate, equivalent_core, field_range, generate, responses
from asr_phase2_audit import replace
from asr_phase3_model import initial_profile, project
from asr_phase3_run import PIN
from simulation_lab import advance_season

SYSTEMS = ('compact', 'legacy', 'split', 'primitives')
# The standard product uses a single contact/power/suppression signal at both
# outlets. Split only the consumers that have independent baseball meanings.
MATCH_CHANNELS = (
    ('strike-.23*c+strikeout*k', 'strike-.23*(c+dc)+strikeout*k'),
    ('power+slug*w-hr_suppression*h', 'power+slug*(w+dw)-hr_suppression*(h+dh)'),
    ('base=contact*c-hit_suppression*h', 'base=contact*(c-dc)-hit_suppression*(h-dh)'),
    ('.19,.18*w', '.19,.18*(w-dw)'),
)


def adapt(ability, role):
    return dict(ability, skill=_study.core(ability, role))


def corrected_range(ability, fit):
    return field_range(ability['field'], fit) if _study.defense == 'realization' else fit


class Study:
    def __init__(self, seed, system, defense='legacy', spread=8):
        self.seed = seed
        self.system = system
        self.defense = defense
        self.spread = spread
        self._cache = {}
        self.practiced = {}
        self.ledger = []

    def profile(self, ability, role):
        cache_key = (ability['id'], tuple(ability['skill']), role)
        if cache_key not in self._cache:
            self._cache[cache_key] = generate(ability['skill'], role, self.seed, ability['id'], self.spread)
        p = self._cache[cache_key].copy()
        for key, value in self.practiced.get(ability['id'], {}).items():
            if key in p:
                p[key] += value
        return p

    def core(self, ability, role):
        if self.system == 'primitives':
            return equivalent_core(role, self.profile(ability, role))
        adjusted = [v+self.practiced.get(ability['id'], {}).get(i, 0)
                    for i, v in enumerate(ability['skill'])]
        a = dict(ability, skill=adjusted)
        if self.system != 'split':
            return project(a, role, self.system)['skill']
        rng = Random(f'asr-split-v1:{self.seed}:{ability["id"]}:{role}')
        profile = initial_profile(a,role,'split')
        for key in profile:
            profile[key] += rng.gauss(0,2.8 if key=='velocity_kmh' else 8)
        result = project(a,role,'split',profile)['skill']
        center = (fsum(result)-fsum(adjusted))/3
        return [v-center for v in result]

    def channels(self, ability, role):
        if self.system != 'primitives':
            return (0., 0.)
        from match_model import ratings

        values = responses(role, self.profile(ability, role))
        center = equivalent_core(role, self.profile(ability, role))
        # Offset paired outlets in transformed rating units. All technology
        # and contextual adjustments still enter through the shared rating.
        weights = [(values[0], values[2]), (values[1], values[3])] if role == 'B' else [(values[1],), (values[2],)]
        def converted(pair):
            inputs = (pair[0], pair[-1], center[2]) if role == 'B' else (center[0], pair[0], center[2])
            return ratings(inputs, role, 0)
        one, two = map(converted, weights)
        return ((one[0]-two[0])/2, (one[1]-two[1])/2) if role == 'B' else (0., (one[1]-two[1])/2)

    def settle_dose(self, player, year, dose):
        """Apply owner C accounting before the research market observation."""
        if dose == 0:
            return 0., 0.
        role, ability = player.role, player.ability
        selected = (player.id + year) % 4
        menu = tuple(PRACTICE[role])[selected]
        budget = allocate(role, menu, dose)
        primary = budget['primary']
        if self.system != 'primitives':
            # Shared nominal budget in legacy coordinates, preserving the
            # physical/latent addition for each menu.
            mapping = ((0, 0, 1, 2, 1) if role == 'B' else (0, 1, 0, 2, 1))
            applied = dict.fromkeys(range(3), 0.)
            for index, value in zip(mapping, primary.values()):
                applied[index] += value
            primary = applied
        accum = self.practiced.setdefault(player.id, {})
        for key, delta in primary.items():
            accum[key] = accum.get(key, 0.)+delta
        for key, delta in budget['secondary'].items():
            if key == 'learning':
                from latent import attributes
                attributes(ability)['learning'] += delta
            elif key == 'catching':
                from positioning import catching
                ability[key] = catching(ability)+delta
            else:
                ability[key] += delta
        return fsum(primary.values()), fsum(budget['secondary'].values())


def write_engine(bundle, path):
    integrated = bundle['integrated.py']
    for old, new in (
        ("ratings(effective(a),'B',match_model)", "ratings(effective(_asr_adapt(a,'B')),'B',match_model)"),
        ('       values=effective(a)', "       values=effective(_asr_adapt(a,'P'))"),
        ("     t['field'][j]=defensive_rating(a,5,f)", "     t['field'][j]=defensive_rating(a,5,_asr_range(a,f))"),
        ("    t['defense']+=.15*sum", "    if _asr_legacy_arm():t['defense']+=.15*sum"),
        ("    t['no_steals']=", "    t['asr_b']=[_asr_channels(a,'B') for a in c['B']]\n    t['asr_p']=[_asr_channels(a,'P')[1] for a in c['P']]\n    t['no_steals']="),
    ):
        integrated = replace(integrated, old, new)
    bundle['integrated.py'] = integrated + '\nfrom asr_architecture_run import adapt as _asr_adapt, corrected_range as _asr_range, channels as _asr_channels, legacy_arm as _asr_legacy_arm\n'
    match = bundle['match.py']
    for old, new in MATCH_CHANNELS:
        match = replace(match, old, new)
    match = replace(match, "   intentional=(j in d.get", """   dc,dw=a['asr_b'][i] if 'asr_b' in a else (0.,0.)
   dh=d['asr_p'][j] if 'asr_p' in d else 0.
   intentional=(j in d.get""")
    bundle['match.py'] = match
    for module, old, new in (
        ('form.py', "sum(p.ability['skill'])", "sum(_asr_core(p.ability,p.role))"),
        ('positioning.py', "sum(p.ability['skill'])/3", "sum(_asr_core(p.ability,p.role))/3"),
        ('economy_policy3.py', "skill=mean(a['skill'])", "skill=mean(_asr_core(a,player.role))"),
    ):
        bundle[module] = replace(bundle[module], old, new) + '\nfrom asr_architecture_run import core as _asr_core\n'
    for name, source in bundle.items():
        (path/name).write_text(source)


def core(ability, role):
    return _study.core(ability, role)


def channels(ability, role):
    return _study.channels(ability, role)


def legacy_arm():
    return _study.defense == 'legacy'


def summary(values):
    ordered = sorted(values)
    return dict(n=len(ordered), mean=mean(ordered), sd=pstdev(ordered),
                p10=ordered[len(ordered)//10], p90=ordered[(len(ordered)-1)*9//10],
                maximum=ordered[-1], above_100=sum(x>100 for x in ordered))


def natural(seed, system, args):
    global _study
    from awards import batting
    from browser_bridge import Bridge, current_players
    from unittest.mock import patch
    import offseason

    def prepare(state, awards, store):
        # First-year ability is generated at the first relevant access. IDs
        # do not change across roster movement or temporary retirement.
        year = state['next_year']
        assert year not in {row['year'] for row in _study.ledger}
        _study._cache.clear()
        earned = [p for p in store.players.values() if p.league != 'retired']
        totals = [tuple(_study.settle_dose(p, year, args.dose)) for p in earned]
        result = prepare_market(state, awards, store)
        staged = state['offseason']['market']
        _study.ledger.append(dict(year=year, players=len(earned),
            primary=fsum(x for x,_ in totals), secondary=fsum(y for _,y in totals),
            release=sum(v=='release' for v in staged['exits'].values()),
            retirees=sum(v=='voluntary_retire' for v in staged['exits'].values()),
            offers=len(staged['signed']), fa=sum(v=='fa' for v in staged['rights'].values())))
        return result

    _study = Study(seed, system, args.defense)
    prepare_market = offseason.prepare_market
    bridge = Bridge()
    with redirect_stdout(StringIO()), patch.object(offseason, 'prepare_market', prepare):
        command = dict(op='new', seed=seed, role='B', teams=args.teams,
                       games=(args.games,args.farm_games), economy_policy=3, match_model=0)
        bridge.step(command)
        # Keep initial draft IDs from the same production pool for all variants.
        init = current_players(bridge.state)
        initialization = {role: summary([mean(_study.core(p['ability'],role))
                            for p in init if p['role']==role]) for role in AXES}
        rows = []
        # The product initial pool is real. Score it without using hidden
        # talent, and keep the same protagonist for the natural experiment.
        shortlist = {}
        for role in AXES:
            candidates = [p for p in init if p['role']==role and p['ability']['profile']['entry_route']!='不明']
            scout = Random(f'DBE-draft:{seed}:{role}')
            candidates = scout.sample(candidates, min(3,len(candidates)))
            shortlist[role] = sorted(
                (dict(id=p['id'], observed=mean(_study.core(p['ability'],role))) for p in candidates),
                key=lambda row: (-row['observed'],row['id']))
        if args.draft_select:
            baseline_ids = [p['id'] for p in init]
            bridge.step(dict(command, candidate=shortlist['B'][0]['id'], confirm=True))
            assert bridge.state['focus'] == shortlist['B'][0]['id']
            assert [p['id'] for p in current_players(bridge.state)] == baseline_ids
        for _ in range(args.years):
            assert not bridge.state.get('offseason')
            event_start = advance_season(bridge, bridge.step)
            state=bridge.state
            year=state['next_year']-1
            roster=current_players(state)
            groups={'B':Counter(), 'P':Counter()}
            for p in roster:
                groups[p['role']].update(p['records'].get(f'{year}:first', {}))
            totals, pitchers=groups['B'], groups['P']
            hits, ab, pa=batting(totals)
            field={k:totals[k] for k in ('FCH','FO','FE','FCE','FTE','SB','CS')}
            pitching={k:pitchers[k] for k in ('O','R','ER','G')}
            active=[p for p in roster if p['league'] in ('first','farm')]
            events=Counter(e['event'] for e in state['events'][event_start:])
            contracts=state['economy']['active']
            rows.append(dict(year=year, pa=pa, avg=hits/ab, hr=totals['HR'], k=totals['K'], bb=totals['BB'],
                field=field, pitching=pitching,
                initial=initialization, events=events, market=_study.ledger[-1],
                active={role: summary([mean(_study.core(p['ability'],role)) for p in active if p['role']==role])
                        for role in AXES},
                core_tail={role: summary([max(_study.core(p['ability'],role)) for p in active if p['role']==role])
                           for role in AXES},
                age=summary([p['ability']['age'] for p in active]),
                salary=summary([c['salary'] for c in contracts.values()])))
    return dict(seed=seed,system=system,shortlist=shortlist,focus=bridge.state['focus'],years=rows)


def fixed_pa(source, args):
    """Execute the actual non-contextual PA decision branch at matched exposure."""
    import dbe_v06
    from match_model import ratings

    start = source.index("   elif r.random()<adj(bb_base")
    end = source.index("   if modern and ev", start)
    code = "def judge(r,c,w,e,k,h,z,dc,dw,dh):\n" + """   adj=dbe_v06.adj
   bb_base,k_base,hr_base,hit_base=.078,.21,.027,.295
   eye,control,slug,contact=.25,.22,.68,.12
   strikeout,hr_suppression,hit_suppression=.28,.25,.12
   f=power=strike=0.
   d={'line':list(range(9)), 'field':[0.]*9, 'defense':0.,
      'B':[Counter() for _ in range(9)], 'errors':0}
   tactical=True
""" + source[start:end].replace("   elif", "   if", 1) + "   return ev\n"
    from fielding import opportunity, record as field_record
    ns = dict(dbe_v06=dbe_v06, Counter=Counter, opportunity=opportunity, field_record=field_record)
    exec(compile(code, 'match.py fixed PA research extract', 'exec'), ns)
    judge = ns['judge']
    def observe(seed, role, study, ability):
        values=study.core(ability,role)
        flat=ratings([55,55,55],'P' if role=='B' else 'B',0)
        rated=ratings(values,role,0)
        offsets=study.channels(ability,role)
        rng=Random(seed)
        inputs=(*rated,*flat,*offsets,0.) if role=='B' else (*flat,*rated,0.,0.,offsets[1])
        return dict(core=values, mean=mean(values), pa=args.pa,
                    counts=Counter(judge(rng,*inputs) for _ in range(args.pa)))

    # Competing shapes have exactly equal unweighted reference ratings.
    rows=[]
    for seed in args.seeds:
        for role in AXES:
            for shape, raw in (('flat',[55,55,55]),('first',[75,45,45]),
                               ('second',[45,75,45]),('third',[45,45,75])):
                for system in args.systems:
                    study=Study(seed,system)
                    ability={'id':1,'skill':raw}
                    rows.append(dict(seed=seed,role=role,shape=shape,system=system,reference=raw,
                                     **observe(seed,role,study,ability)))
            if args.mechanisms:
                ability={'id':1,'skill':[55,55,55]}
                study=Study(seed,'primitives',spread=0)
                rows.append(dict(seed=seed,role=role,system='primitives',mechanism='flat',
                                 **observe(seed,role,study,ability)))
                for axis in AXES[role]:
                    focused=dict.fromkeys(AXES[role],55)
                    focused[axis]+=10
                    center=mean(equivalent_core(role,focused))-55
                    study.practiced[1]={name:v-55-center for name,v in focused.items()}
                    rows.append(dict(seed=seed,role=role,system='primitives',
                        mechanism='centered_axis',choice=axis,**observe(seed,role,study,ability)))
                for menu in PRACTICE[role]:
                    study.practiced[1]=allocate(role,menu,4)['primary']
                    rows.append(dict(seed=seed,role=role,system='primitives',
                        mechanism='dose_4',choice=menu,**observe(seed,role,study,ability)))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',default=PIN)
    parser.add_argument('--seeds',type=int,nargs='+',default=[11221,11222])
    parser.add_argument('--systems',nargs='+',choices=SYSTEMS,default=list(SYSTEMS))
    parser.add_argument('--years',type=int,default=3)
    parser.add_argument('--teams',type=int,default=12)
    parser.add_argument('--games',type=int,default=143)
    parser.add_argument('--farm-games',type=int,default=120)
    parser.add_argument('--pa',type=int,default=10000)
    parser.add_argument('--mechanisms',action='store_true',
                        help='also probe isolated five-axis shapes and equal four-unit menu allocations')
    parser.add_argument('--dose',type=float,default=1)
    parser.add_argument('--draft-select',action='store_true',
                        help='choose the highest observed batter on the real three-candidate draft shortlist')
    parser.add_argument('--defense',choices=('legacy','realization'),default='legacy')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.years<0 or args.pa<0 or args.teams<2 or args.teams%2 or min(args.games,args.farm_games)<1:
        parser.error('invalid years, workload or schedule')
    if not isfinite(args.dose) or args.dose<0:
        parser.error('invalid dose')
    revision=subprocess.check_output(['git','rev-parse','--verify','--end-of-options',args.revision+'^{commit}'],text=True).strip()
    raw=subprocess.check_output(['git','show',f'{revision}:engine_bundle.json'])
    bundle=json.loads(raw)
    with TemporaryDirectory() as work:
        sys.path.insert(0,work)
        sys.modules['asr_architecture_run']=sys.modules[__name__]
        write_engine(bundle,Path(work))
        fixed=fixed_pa(bundle['match.py'],args) if args.pa else []
        worlds=[natural(seed,system,args) for seed in args.seeds for system in args.systems] if args.years else []
    payload=dict(revision=revision, bundle_sha256=sha256(raw).hexdigest(),
                 config={k:v for k,v in vars(args).items() if k not in ('output','revision')}, fixed=fixed, worlds=worlds)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2)+'\n')


if __name__=='__main__':
    main()
