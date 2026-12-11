"""Predeclared annual adaptive policies using observable career information. Research only."""
import argparse, copy, hashlib, json, sys, tempfile
from pathlib import Path
from contextlib import redirect_stdout

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--years',type=int,default=3)
    p.add_argument('--seeds',type=int,nargs='+',default=[42,101])
    p.add_argument('--teams',type=int,default=2)
    p.add_argument('--games',type=int,nargs=2,default=[36,30])
    p.add_argument('--lab',type=Path,required=True)
    p.add_argument('--role',choices=['B','P'],required=True)
    p.add_argument('--model',type=int,choices=[0,2],default=0)
    p.add_argument('--output',type=Path,default=Path('paired-career-results.json'))
    a=p.parse_args()
    raw=a.bundle.read_bytes()
    sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    expected='d68d631a1cabbe9d57fae5a9e689710d0553fad1'
    if sha!=expected: raise ValueError(f'wrong bundle {sha}')
    with tempfile.TemporaryDirectory() as tmp:
        for name,source in json.loads(raw).items():
            if Path(name).name!=name or not name.endswith('.py'): raise ValueError(name)
            (Path(tmp)/name).write_text(source,encoding='utf-8')
        sys.path.insert(0,tmp)
        sys.path.insert(0,str(a.lab.resolve().parent))
        from simulation_lab import advance_season
        from browser_bridge import Bridge,current_players,calendar_day
        from offseason import market_pending,pending
        from mentoring import candidates
        from player_store import Player
        def focus(s): return next(q for q in current_players(s) if q['id']==s['focus'])
        def snapshot(s):
            q=focus(s)
            return dict(id=q['id'],club=q['club'],league=q['league'],ability=copy.deepcopy(q['ability']),
                        fatigue=q['fatigue'],injured_until=q['injured_until'],records=copy.deepcopy(q['records']))
        results=[]
        with redirect_stdout(sys.stderr):
            for seed in a.seeds:
                for role,primary in [(a.role,'contact' if a.role=='B' else 'strikeout')]:
                    base=Bridge()
                    base.step(dict(op='new',seed=seed,role=role,teams=a.teams,games=a.games,
                                   foundation_policy=1,match_model=a.model,economy_policy=2))
                    initial=copy.deepcopy(base.state)
                    for plan in ['balanced',primary,'analysis','mentor','adaptive_stage','adaptive_competition']:
                        b=Bridge();b.state=copy.deepcopy(initial)
                        annual=[]; actions=[]
                        try:
                            for _ in range(a.years):
                                s=b.state;q=focus(s);year=s['next_year']; start=snapshot(s)
                                if q['league']=='retired':break
                                if q['league'] in ('first','farm'):
                                    chosen=plan
                                    reason='fixed'
                                    view=b.view()
                                    peers=view['mentor_options']
                                    a0=q['ability']
                                    age=a0['age']
                                    prev=q['records'].get(f'{year-1}:first',{})
                                    gap=view['career_info']['competition']['reference'] if view['career_info']['competition'] else None
                                    mentor_gap=max((max(y-x for x,y in zip(a0['skill'],m['skill'])) for m in peers),default=0)
                                    if plan=='adaptive_stage':
                                        if age>=32:
                                            chosen=primary;reason='age>=32 maintenance proxy'
                                        elif q['league']=='farm' and mentor_gap>=12:
                                            chosen='mentor';reason='farm with available skill gap'
                                        elif q['league']=='first' and prev.get('G',0)>= (35 if role=='B' else 12) and len(a0.get('technologies',[]))<3:
                                            chosen='analysis';reason='established with open technology slots'
                                        else:
                                            chosen=primary;reason='build core ability'
                                    elif plan=='adaptive_competition':
                                        if q['league']=='farm' and gap and gap['score_gap']>=-12:
                                            chosen=primary;reason='near promotion threshold'
                                        elif q['league']=='farm' and mentor_gap>=15:
                                            chosen='mentor';reason='large observed mentor gap'
                                        elif len(a0.get('technologies',[]))<3 and age<33:
                                            chosen='analysis';reason='open technique slots'
                                        else:
                                            chosen=primary;reason='core ability or maintenance'
                                    if chosen=='mentor':
                                        if peers:
                                            b.act(dict(op='mentor',partner=peers[0]['id']))
                                            actions.append(dict(year=year,plan=chosen,reason=reason,partner=peers[0]['id'],mentor_gap=mentor_gap))
                                        else:
                                            b.step(dict(op='season_training',plan='balanced'))
                                            actions.append(dict(year=year,plan='balanced',reason='no mentor'))
                                    else:
                                        b.step(dict(op='season_training',plan=chosen))
                                        actions.append(dict(year=year,plan=chosen,reason=reason,mentor_gap=mentor_gap,competition=gap))
                                captured={}
                                def capture(s):
                                    awards=s['offseason']['market_awards']
                                    captured.update(before=snapshot(s),
                                      war=awards['war'].get(str(s['focus']),awards['war'].get(s['focus'])),
                                      moves=[e for e in s['offseason']['result']['events'] if s['focus'] in (e.get('up'),e.get('down'))])
                                advance_season(b,b.step,observe_market=capture)
                                s=b.state
                                annual.append(dict(year=year,start=start,after=snapshot(s),**captured,
                                  earnings=s['economy'].get('earnings',{}).get(str(year)),
                                  contract=s['economy']['active'].get(str(s['focus'])),
                                  events=[e for e in s['events'] if e.get('id')==s['focus'] and e.get('year')==year]))
                            results.append(dict(seed=seed,role=role,plan=plan,initial=snapshot(initial),annual=annual,actions=actions))
                        except Exception as e:
                            results.append(dict(seed=seed,role=role,plan=plan,annual=annual,actions=actions,error=repr(e)))
        a.output.write_text(json.dumps(dict(bundle_sha=sha,teams=a.teams,games=a.games,years=a.years,role=a.role,model=a.model,results=results),ensure_ascii=False,indent=2),encoding='utf-8')
        if any('error' in r for r in results):raise SystemExit(1)
if __name__=='__main__':main()
