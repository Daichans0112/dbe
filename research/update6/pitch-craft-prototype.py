"""Matched repertoire tactical allocation probe. Research only, coefficients hypothetical."""
import importlib.util
from pathlib import Path
from dataclasses import replace
import json, math
spec=importlib.util.spec_from_file_location('repertoire',Path(__file__).with_name('repertoire-prototype.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
# Profiles are deliberately hypothetical hitter vulnerabilities, not actual scouting data.
profiles={'neutral':(0,0),'fastball_hitter':(-.7,.7),'breaking_hitter':(.7,-.7)}
def evaluate(ps,craft,profile,encounters=0):
    # Merge identical offerings before allocation so aliases cannot create extra value.
    merged={}
    for p in ps:
        key=(p.velocity,p.x,p.y,p.deception,p.suppression,p.command,p.mastery)
        merged[key]=replace(p,share=p.share+merged[key].share) if key in merged else p
    ps=[p for p in merged.values() if p.share>0]
    a=max(0,min(1,craft/100))
    def weakness(p):return profile[0] if p.velocity>=150 else profile[1]
    # Reallocate a bounded fraction of habitual usage according to matchup and command.
    scores=[weakness(p)+.25*(p.command-50)/25 for p in ps]
    weights=[p.share*math.exp(1.5*s) for p,s in zip(ps,scores)]
    total=sum(weights)
    shares=[(1-.45*a)*p.share+.45*a*w/total for p,w in zip(ps,weights)]
    q=[replace(p,share=s) for p,s in zip(ps,shares)]
    k,h,z,contrast=m.metrics(q,craft)
    matchup=sum(p.share*p.mastery*weakness(p) for p in q)
    # Familiarity proxy: later encounters reduce deception, mitigated by variety and craft.
    familiarity=min(2,max(0,encounters))*.35*(1-.6*a*contrast)
    k+=matchup-familiarity
    h+=.4*matchup-.5*familiarity
    return dict(shares=[round(s,4) for s in shares],prob=m.probabilities(k,h,z),familiarity=familiarity)
def probe():
    out={}
    for name in ('power_low_craft','finesse','elite'):
        ps,_=m.fixture()[name]
        out[name]={str(c):{p:{str(e):evaluate(ps,c,v,e) for e in (0,2)} for p,v in profiles.items()} for c in (35,85)}
    return out
def test():
    for ps,c in m.fixture().values():
        for v in profiles.values():
            a=evaluate(ps,c,v);b=evaluate(ps,c,v,2)
            assert abs(sum(a['prob'].values())-1)<1e-12
            assert b['prob']['K']<=a['prob']['K']
            split=[replace(ps[0],share=ps[0].share/2)]*2+ps[1:]
            assert all(abs(a['prob'][k]-evaluate(split,c,v)['prob'][k])<1e-12 for k in a['prob'])
            assert abs(sum(a['shares'])-1)<.001
    return 'PASS'
if __name__=='__main__':
    result=probe()
    compact={n:{c:{p:{e:{'K':round(v['prob']['K']*100,3),'BB':round(v['prob']['BB']*100,3),'HR':round(v['prob']['HR']*100,3),'shares':v['shares']} for e,v in es.items()} for p,es in ps.items()} for c,ps in cs.items()} for n,cs in result.items()}
    print(json.dumps(dict(test=test(),result=compact),indent=2))
