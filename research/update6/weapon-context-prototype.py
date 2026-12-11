"""Research-only contextual weapon probe: bounded redistribution in normalized matchup units.
Not a match simulation. No engine mutations. All values provisional.
"""
from math import exp
from collections import defaultdict
import json

# Contexts are hypothetical mutually exclusive opportunities for a single weapon.
# Reallocate strength, rather than add a free second copy of a core rating.
WEAPONS={
 'P':{
  'two_strike_finisher': ('two_strikes', .30, .25, 'K'),
  'first_look_deception': ('first_look', .25, .30, 'K'),
  'groundball_escape': ('runner_first', .22, .30, 'BIP_OUT'),
 },
 'B':{
  'high_ball_power': ('high_ball', .25, .30, 'HR'),
  'two_strike_contact': ('two_strikes', .30, .25, 'K_AVOID'),
  'selective_patience': ('wild_pitcher', .20, .30, 'BB'),
 }
}
def logit_shift(p,delta):
    return p*exp(delta)/(1-p+p*exp(delta))
def shift(prob,delta,pivot):
    # Shift one conditional event, preserving total probability.
    sign=-1 if pivot=='K_AVOID' else 1
    return logit_shift(prob,sign*delta)
def allocation(active,exposure,strength):
    return strength if active else -strength*exposure/(1-exposure)
def probe():
    base={'K':.21,'K_AVOID':.21,'BIP_OUT':.705,'HR':.027,'BB':.078}
    rows=[]
    for role,ws in WEAPONS.items():
        for name,(context,ref,strength,pivot) in ws.items():
            for exposure in (.1,ref,.5):
                p=base[pivot]
                on=shift(p,allocation(True,ref,strength),pivot)
                off=shift(p,allocation(False,ref,strength),pivot)
                rows.append(dict(role=role,weapon=name,context=context,exposure=exposure,
                    baseline=p,active=on,inactive=off,mixed=exposure*on+(1-exposure)*off))
    return rows
def test():
    for role,ws in WEAPONS.items():
        for name,(_,ref,strength,pivot) in ws.items():
            assert 0<ref<1 and 0<strength<=.3
            assert abs(ref*allocation(True,ref,strength)+(1-ref)*allocation(False,ref,strength))<1e-12
            assert allocation(True,ref,strength)>0>allocation(False,ref,strength)
            for p in (.01,.21,.5,.99):
                a=shift(p,strength,pivot)
                assert 0<a<1
                assert (a<p)==(pivot=='K_AVOID')
    return 'PASS'
if __name__=='__main__':print(json.dumps(dict(tests=test(),rows=probe()),indent=2))
