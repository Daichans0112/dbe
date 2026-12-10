"""Compare focus plans through the normal career action path on the same drafts."""
from contextlib import redirect_stdout
import io
import json
from browser_bridge import Bridge, current_players
from simulation_lab import advance_season

def focus(bridge):
    return next(p for p in current_players(bridge.state) if p['id']==bridge.state['focus'])


def audit(seed, plan):
    bridge=Bridge()
    bridge.step(dict(op='new',seed=seed,role='B',teams=2,games=(72,60)))
    rows=[]
    for _ in range(5):
        before=focus(bridge)['ability']['skill'][:]
        if focus(bridge)['league']!='retired':
            bridge.step(dict(op='season_training',plan=plan))
        during={}
        def capture(state):
            p=next(p for p in state['offseason']['result']['players'] if p['id']==state['focus'])
            during.update(skill=p['ability']['skill'][:],league=p['league'],fatigue=p['fatigue'],
                          record={k:v for k,v in p['records'].items() if k.startswith(str(state['next_year']))})
        advance_season(bridge,bridge.step,observe_market=capture)
        p=focus(bridge)
        rows.append(dict(before=before,during=during,after=p['ability']['skill'][:],league=p['league'],
                         awakening_count=len(p['ability'].get('secret_awakenings',[])),
                         techniques=len(p['ability'].get('technologies',[]))))
    return dict(seed=seed,plan=plan,rows=rows)


if __name__=='__main__':
    with redirect_stdout(io.StringIO()):
        results=[audit(seed,plan) for seed in (509,510) for plan in ('balanced','contact','analysis')]
    print(json.dumps(results,indent=2))
