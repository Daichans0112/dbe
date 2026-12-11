"""Research: separate pitch family, velocity, movement and hitter adaptation.
Hypothetical coefficients; PA proxy, not actual pitch sequencing."""
import importlib.util,sys,math,json
from pathlib import Path
from dataclasses import replace
spec=importlib.util.spec_from_file_location('rep',Path(__file__).with_name('repertoire-prototype.py'))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
profiles={'neutral':(0,0,0,0,0),'fastball_specialist':(-.8,0,0,0,0),'velocity_specialist':(0,-.8,0,0,0),'vertical_weakness':(0,0,0,.8,0),'horizontal_weakness':(0,0,.8,0,0),'timing_weakness':(0,0,0,0,.8)}
def weakness(p,profile,reference):
    family,velo,horiz,vert,timing=profile
    return max(-1.5,min(1.5,family*(1 if p.name=='fastball' else -.5)+velo*max(0,min(1,(p.velocity-140)/20))+horiz*min(1,abs(p.x)/20)+vert*min(1,max(0,-p.y)/20)+timing*min(1,abs(reference-p.velocity)/30)))
def evaluate(ps,craft,profile,encounters=0,adaptation=50):
    merged={}
    for p in ps:
        key=(p.name,p.velocity,p.x,p.y,p.deception,p.suppression,p.command,p.mastery)
        merged[key]=replace(p,share=p.share+merged[key].share) if key in merged else p
    ps=[p for p in merged.values() if p.share>0]
    reference=max((p.velocity for p in ps if p.name=='fastball'),default=max(p.velocity for p in ps))
    a=m.clamp(craft/100)
    ws=[weakness(p,profile,reference) for p in ps]
    weights=[p.share*math.exp(1.5*(w+.25*(p.command-50)/25)) for p,w in zip(ps,ws)]
    q=[replace(p,share=(1-.45*a)*p.share+.45*a*w/sum(weights)) for p,w in zip(ps,weights)]
    k,h,z,contrast=m.metrics(q,craft)
    matchup=sum(p.share*p.mastery*w for p,w in zip(q,ws))
    familiar=min(2,max(0,encounters))*.35*(.5+m.clamp(adaptation/100))*(1-.6*a*contrast)
    return dict(K=round(100*m.probabilities(k+matchup-familiar,h+.4*matchup-.5*familiar,z)['K'],4),shares={p.name:round(p.share,4) for p in q})
def probe():
    return {n:{p:{str(c):evaluate(ps,c,v) for c in (35,85)} for p,v in profiles.items()} for n,(ps,_) in m.fixture().items() if n!='power_high_craft'}
def test():
    slow=m.fixture()['finesse'][0][0]
    fork=m.fixture()['elite'][0][1]
    assert weakness(slow,profiles['fastball_specialist'],139)<0
    assert weakness(fork,profiles['fastball_specialist'],166)>0
    assert weakness(fork,profiles['velocity_specialist'],166)<0
    for ps,c in m.fixture().values():
        for v in profiles.values():
            a=evaluate(ps,c,v)
            assert abs(sum(a['shares'].values())-1)<.001
            assert evaluate(ps,c,v,2,85)['K']<=evaluate(ps,c,v,2,35)['K']
            assert evaluate([replace(ps[0],share=ps[0].share/2)]*2+ps[1:],c,v)==a
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(test=test(),result=probe()),indent=2))
