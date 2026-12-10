"""Observe event selection without modifying saved game state."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
import json
import argparse
import integrated
from checkpoint import new
from daily_checkpoint import advance_days
from offseason import finish
from season_events import offer

def run(seed, years, teams, games, *, selection_version=2):
    eligible, selected, accepted = Counter(), Counter(), Counter()
    original_resolve = integrated.resolve
    def observe(p, day, year, **kwargs):
        role = p['role']
        event = offer(p, day, year, **kwargs,
                      audit=lambda kinds: eligible.update((role,k) for k in kinds))
        selected[role,event['kind']] += 1
        return event
    def resolve(p,event,year,decision):
        if decision:
            accepted[p.role,event['kind']] += 1
        return original_resolve(p,event,year,decision)
    with redirect_stdout(StringIO()), patch.object(integrated,'contextual_offer',observe), patch.object(integrated,'resolve',resolve):
        state = new(seed,teams,games,event_selection_version=selection_version)
        for _ in range(years):
            state = finish(advance_days(state,max(games),True))
    assert selected, 'no NPC offers observed'
    assert all(n <= selected[k] for k,n in accepted.items())
    assert all(n <= eligible[k] for k,n in selected.items()), 'selected event missing eligibility evidence'
    return [dict(role=r,kind=k,eligible=eligible[r,k],selected=selected[r,k],accepted=accepted[r,k])
            for r,k in sorted(eligible.keys() | selected.keys())]

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--years',type=int,default=2)
    p.add_argument('--teams',type=int,default=12)
    p.add_argument('--games',type=int,nargs=2,default=[143,120])
    p.add_argument('--selection-version',type=int,choices=(1,2),default=2)
    a=p.parse_args()
    print(json.dumps(run(a.seed,a.years,a.teams,tuple(a.games),selection_version=a.selection_version),ensure_ascii=False,indent=2))
