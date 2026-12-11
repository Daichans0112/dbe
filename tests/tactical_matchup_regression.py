"""Test verified seasonal evidence and new situational choices through real games."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO

from integrated import run
from player_store import Player
from season_events import offer, resolve


def simulate(partial=None, day=1):
    with redirect_stdout(StringIO()):
        return run(42, teams=2, games=(42, 35), resume=partial, stop_day=day)


def evidence():
    fixtures=(
        ('groundball_escape','P',{'DP':3,'O':42}),
        ('productive_contact','B',{'RBI':14,'SF':2}),
        ('open_base_escape','P',{'HR':8,'G':12}),
    )
    for kind,role,record in fixtures:
        p=dict(id=1,role=role,club=0,league='first',
               ability=dict(age=24,skill=[65]*3,talent=[70]*3),
               records={'2027:first':record})
        choice=offer(p,40,2027,expanded=True)
        assert choice['kind']==kind
        assert offer(dict(p, records={}),40,2027,expanded=True)['kind']!=kind
        player=Player(**deepcopy(p))
        assert resolve(player,choice,2027,True)['effect']['days']==7
        assert player.ability['event_tactic']==dict(kind=kind,until=47)


def local_totals(partial, role, club):
    table=partial['league_states']['first']['teams'][club]
    return sum((Counter(x) for x in table[role]), Counter())


def actual_games():
    base=simulate()
    parties=base['rosters']['first']
    controls={p['id']:p for p in base['players']}
    # Put contrasting hitters in the same observed roster to force enough
    # repeatable decisions in the short match sample.
    for index,pid in enumerate(parties[1]['B']):
        controls[pid]['ability']['skill'][1]=90 if index%2==0 else 30
    start=local_totals(base,'P',0)
    reference=simulate(deepcopy(base),28)
    original=local_totals(reference,'P',0)
    for kind,role,observed in (
        ('groundball_escape','P',('DP','1B')),
        ('open_base_escape','P',('BB','IBB')),
        ('productive_contact','B',('SF','RBI','K')),
    ):
        sample=deepcopy(base)
        selected=set(parties[0][role])
        for player in sample['players']:
            if player['id'] in selected:
                player['ability']['event_tactic']=dict(kind=kind,until=28)
        actual=simulate(deepcopy(sample),28)
        result=local_totals(actual,role,0)
        ref=local_totals(reference,role,0)
        assert [result[k] for k in observed] != [ref[k] for k in observed]
        if kind=='open_base_escape':
            assert original['IBB'] == start['IBB'] == 0
            assert 0 < result['IBB'] <= result['BB']
            assert result['IBB'] == local_totals(actual,'B',1)['IBB']
            assert actual==simulate(simulate(deepcopy(sample),13),28)
        print(kind, observed, [ref[k] for k in observed], [result[k] for k in observed])


if __name__=='__main__':
    evidence()
    actual_games()
    print('PASS three situational career choices, joined ledger and checkpoint reproducibility')
