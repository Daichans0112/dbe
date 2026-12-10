"""Replay frozen labor markets and isolate changes before tuning policy."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from statistics import mean, median
from unittest.mock import patch

import career
import market_clearing
from contract_market import stage
from awards import batting
from economy_policy3 import projected
from foundation import first_team_workload
from player_store import Player
from daily_checkpoint import advance_days


def run_market(state, switches):
    players = [Player(**deepcopy(p)) for p in state['offseason']['result']['players']]
    for p in players:
        p.ability['foundation_policy'] = 0
    awards = state['offseason']['market_awards']
    awards = dict(awards, war={int(pid): value for pid, value in awards['war'].items()})
    year, days = state['next_year'], state['games'][0]
    quotes = set()
    original_clear = market_clearing.clear

    def trace_clear(players, raw, *args, **kwargs):
        quotes.update(q['player'] for q in raw)
        return original_clear(players, raw, *args, **kwargs)

    def with_policy(func, index, switch):
        def call(*args, **kwargs):
            ability = args[index].ability
            old = ability['foundation_policy']
            ability['foundation_policy'] = int(switch)
            try:
                return func(*args, **kwargs)
            finally:
                ability['foundation_policy'] = old
        return call

    with patch.object(career, 'exit_probabilities', with_policy(career.exit_probabilities, 0, switches[0])), \
         patch('economy_policy3.projected', with_policy(projected, 0, switches[1])), \
         patch.object(market_clearing, 'clear', trace_clear):
        result = stage(state, players, awards)
    by_id={str(p.id):p for p in players}
    cohorts={}
    for pid, c in result['economy']['active'].items():
        p=by_id[pid]
        row=p.records.get(f'{year}:first',{})
        role='BAT' if p.role=='B' else 'SP' if row.get('GS',0)>=8 else 'RP'
        qualified=(batting(row)[2]>=250 if role=='BAT' else row.get('O',0)>=(240 if role=='SP' else 90))
        if qualified:
            cohorts.setdefault(role,[]).append((c['salary'],awards['war'].get(int(pid),0)))
    unsigned = set(result['rights']) - result['signed'].keys()
    return dict(
        unsigned=sorted(map(int, unsigned)),
        reasons=Counter((result['rights'][pid], 'quote' if pid in quotes else 'no_quote')
                        for pid in unsigned),
        established=[dict(id=p.id, role=p.role, war=awards['war'].get(p.id, 0),
                          prior_salary=state['economy']['active'][str(p.id)]['salary'],
                          rights=result['rights'][str(p.id)], quote=str(p.id) in quotes)
                     for p in players if str(p.id) in unsigned and
                     (awards['war'].get(p.id, 0) >= 2 or
                      first_team_workload(p, year, days) == 1)],
        regulars={role:dict(n=len(rows),median_salary=median(s for s,w in rows),
                            mean_war=round(mean(w for s,w in rows),3)) for role,rows in cohorts.items()},
        salary_median=median(c['salary'] for c in result['economy']['active'].values()),

    )


def compare(path):
    original=json.loads(path.read_text())
    scenarios={}
    for promotion in (0, 1):
        state=dict(original,foundation_policy=promotion)
        with redirect_stdout(io.StringIO()):
            frozen=advance_days(state,max(state['games']),True)
        for exit_rule,recency in ((0,0),(1,0),(0,1),(1,1)) if promotion==0 else ((0,0),(1,1)):
            record=run_market(frozen,(exit_rule,recency))
            record['reasons']={'/'.join(k):v for k,v in record['reasons'].items()}
            scenarios[f'promotion{promotion}-exit{exit_rule}-recency{recency}']=record
        if promotion==1:
            record=run_market(dict(frozen,market_evidence=1),(1,1))
            record['reasons']={'/'.join(k):v for k,v in record['reasons'].items()}
            scenarios['promotion1-exit1-recency1-workload1']=record
    return dict(seed=original['seed'],year=original['next_year'],scenarios=scenarios)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoints', type=Path, nargs='+')
    args=parser.parse_args()
    print(json.dumps([compare(path) for path in args.checkpoints], indent=2))
