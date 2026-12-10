"""Explain observed FA candidate decisions without modifying the saved market."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from pathlib import Path

from contract_market import stage
from daily_checkpoint import advance_days
from player_store import Player


def audit(path, selected=None):
    state=json.loads(path.read_text())
    if not state.get('offseason'):
        with redirect_stdout(io.StringIO()):
            state=advance_days(state,max(state['games']),True)
    offseason=state['offseason']
    players=[Player(**row) for row in offseason['result']['players']]
    trace=[]
    awards=offseason['market_awards']
    awards=dict(awards,war={int(pid):value for pid,value in awards['war'].items()})
    result=stage(state,players,awards,trace=trace.append)
    assert json.loads(json.dumps(result))==offseason['market'], 'tracing must not change market'
    fa={key for key,right in result['rights'].items() if right=='fa'}
    unsigned=fa-result['signed'].keys()
    details=[row for row in trace if row['player'] in (unsigned if selected is None else selected)]
    return dict(seed=state['seed'],year=state['next_year'],eligible_entrants=len(fa),
                signed=len(fa)-len(unsigned),unsigned=sorted(unsigned,key=int),
                reasons=Counter(row['reason'] for row in details),details=details)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoints',type=Path,nargs='+')
    parser.add_argument('--player',action='append')
    args=parser.parse_args()
    print(json.dumps([audit(p,args.player) for p in args.checkpoints],indent=2))
