"""Evidence and real match tests for the second tactical expansion."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from types import SimpleNamespace

from dbe_v06 import advance
from integrated import run
from player_store import Player
from season_events import offer, resolve


def league(data=None, end=1, seed=42):
    with redirect_stdout(StringIO()):
        return run(seed, teams=2, games=(32, 30), resume=data, stop_day=end)


def mark(state, position, index, kind, **fields):
    pid = state['rosters']['first'][0][position][index]
    player = next(p for p in state['players'] if p['id'] == pid)
    player['ability']['event_tactic'] = dict(kind=kind, until=40)
    player.update(fields)
    return player


def evidence():
    for kind, role, record, ability, player_fields in [
        ('relief_return', 'P', {'GS': 3}, {}, {'injured_until': 38}),
        ('late_advance', 'B', {'G': 20, 'R': 13}, {'speed': 71}, {}),
        ('two_out_power', 'B', {'G': 18, 'HR': 5}, {}, {}),
        ('hold_runner', 'P', {'G': 11, 'SB': 9, 'CS': 2}, {}, {}),
    ]:
        row=dict(id=3, role=role, league='first', club=0,
                 ability=dict(age=27, skill=[60]*3, talent=[61]*3, **ability),
                 records={'2027:first':record}, **player_fields)
        proposal=offer(row,40,2027,expanded=True)
        assert proposal['kind']==kind
        assert offer(dict(row, records={}),40,2027,expanded=True)['kind']!=kind
        p=Player(**deepcopy(row))
        resume=deepcopy(p)
        assert resolve(p,proposal,2027,True)['effect']['days']>=7
        assert p.ability['event_tactic']['kind']==kind
        assert resolve(resume,proposal,2027,False)['effect'] is None
        assert 'event_tactic' not in resume.ability


def running_route():
    player_on_second=(1,0)
    bases=[None,player_on_second,None]
    source=SimpleNamespace(random=lambda: .62)
    no_tactic=advance(bases,'1B',3,0,0,0,source,[0]*9)
    tactic=advance(bases,'1B',3,0,0,0,source,[0]*9,[1])
    assert no_tactic[0][2]==player_on_second and not no_tactic[1]
    assert tactic[1]==[player_on_second] and tactic[0][2] is None


def measured_league():
    initial=league()
    cases=(('two_out_power','B',('HR','K')),('hold_runner','P',('SB','CS','K')),
           ('late_advance','B',('R','1B')),('relief_return','P',('GS','RP')))
    for kind, role, metrics in cases:
        scenario=deepcopy(initial)
        ids=scenario['rosters']['first'][0][role]
        for idx in (range(5) if kind=='relief_return' else range(len(ids))):
            mark(scenario,role,idx,kind)
        reference=league(deepcopy(initial),12)['league_states']['first']['teams'][0]
        actual=league(deepcopy(scenario),12)['league_states']['first']['teams'][0]
        assert any(actual[role][idx]!=reference[role][idx] for idx in range(len(ids)))
        columns=range(5) if kind=='relief_return' else range(len(ids))
        def tallies(team):
            return tuple(sum(team['pg'][i]-team['P'][i]['GS'] if k=='RP'
                             else team[role][i].get(k,0) for i in columns)
                         for k in metrics)
        ref,new=tallies(reference),tallies(actual)
        assert ref!=new
        if kind=='relief_return':
            assert new[0]<ref[0]
            assert actual['pg'][5]>reference['pg'][5]
        print(kind, metrics, ref, new)
    combined=deepcopy(initial)
    mark(combined,'B',0,'late_advance')
    mark(combined,'P',5,'hold_runner')
    assert league(deepcopy(combined),12)==league(league(deepcopy(combined),6),12)


if __name__=='__main__':
    evidence()
    running_route()
    measured_league()
    print('PASS four distinct match-backed career events and split replay')
