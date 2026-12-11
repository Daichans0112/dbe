"""Tracing staged FA offers must have no side effects."""
from unittest.mock import patch

from browser_bridge import current_players
from contract_market import stage
from contract_market_regression import checkpoint
from contracts import initialize
from player_store import Player


def run():
    state=checkpoint()
    players=[Player(**p) for p in current_players(state)]
    state['economy_policy']=3
    state['economy']=initialize(state,players)
    focus=players[0]
    focus.ability['skill']=[90.,90.,90.]
    state['economy']['registration'][str(focus.id)]=145*8
    trace=[]
    with patch('career.exit_probabilities',return_value=(0,0)):
        baseline=stage(state,players,{'war':{}})
        audited=stage(state,players,{'war':{}},trace=trace.append)
    assert audited==baseline
    assert baseline['rights'][str(focus.id)]=='fa'
    rows=[row for row in trace if row['player']==str(focus.id)]
    assert {row['club'] for row in rows}=={0,1}
    assert {row['reason'] for row in rows}>={'vacancy_kept_by_incumbent','quote','selected'}
    assert next(row for row in rows if row['reason']=='quote')['packages']
    for club in state['economy']['clubs']:
        club['cap']=260
    for term in state['economy']['active'].values():
        term['salary']=5
    trace.clear()
    with patch('career.exit_probabilities',return_value=(0,0)):
        capped=stage(state,players,{'war':{}},trace=trace.append)
    assert str(focus.id) not in capped['signed']
    assert any(row['reason']=='budget' and row['player']==str(focus.id) and row['room'][0]==0
               for row in trace)
    print('FA trace kept the market unchanged and explained both clubs')


if __name__=='__main__':
    run()
