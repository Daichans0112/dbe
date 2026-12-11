"""Four distinct year-end choices, actual effects and replayable commitments."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from random import Random

from annual_projects import PROJECTS, apply, options
from checkpoint import new
from daily_checkpoint import advance_days
from health import recovery_rate
from mentoring import teaching
from offseason import choose, finish, pending
from player_store import Player
from positioning import aptitude
from season_events import COPY
from traits import EVENTS


def direct_choices():
    batter = Player(1, 'B', dict(id=1, age=32, speed=60, recovery=70, skill=[70]*3,
                    pos='C', apt={'C':70, '1B':55},
                    mentor_history=[dict(partner=8, gain=.5)]), 0, 'farm',
                    injured_until=160, records={'2026:farm': {'G':50}, '2027:farm': {'G':52}})
    pitcher = Player(2, 'P', dict(age=30, quick=40, stamina=68, skill=[60]*3),
                     0, 'first', records={'2027:first': {'SB':14, 'CS':2}})
    found = {}
    for player in (batter, pitcher):
        for kind, changes, evidence in options(player, 2027, 143, {8}):
            found[kind] = (player, changes, evidence)
    assert set(found) == set(PROJECTS)
    assert len(set(EVENTS) | set(COPY) | set(PROJECTS)) == 60
    retired_mentor = deepcopy(pitcher)
    retired_mentor.ability['technology_history'] = [dict(event='learn', technology=dict(teacher=8))]
    assert 'mentor_succession' in {k for k, _, _ in options(retired_mentor, 2027, 143, {8})}
    assert 'mentor_succession' not in {k for k, _, _ in options(retired_mentor, 2027, 143, set())}
    for kind, (player, changes, evidence) in found.items():
        yes, no = deepcopy(player), deepcopy(player)
        proposal = apply(player, kind, changes, evidence, 2027, None)
        assert 'outcome' not in proposal and len(proposal['options']) == 2
        result = apply(yes, kind, changes, evidence, 2027, 'accept')
        rejected = apply(no, kind, changes, evidence, 2027, 'decline')
        assert len(result['deltas']) == 2 and result['outcome']=='success'
        assert rejected['deltas'] == [] and no.ability['annual_project_history'][-1]['decision']=='decline'
        assert {k:v for k,v in no.ability.items() if k!='annual_project_history'} == player.ability
        if kind == 'position_specialist':
            assert aptitude(yes.ability,'1B') == 57 and aptitude(yes.ability,'C') == 68
        elif kind == 'rebuild_conditioning':
            assert yes.ability['speed'] < player.ability['speed']
            assert recovery_rate('B', 0, (yes.ability['recovery']-50)/15) > recovery_rate('B', 0, (player.ability['recovery']-50)/15)
        elif kind == 'mentor_succession':
            assert teaching(yes.ability) > teaching(player.ability)
            assert result['evidence']['mentor']==8
        else:
            assert yes.ability['quick']==42 and yes.ability['stamina']==66


def offline_transaction():
    with redirect_stdout(StringIO()):
        state = advance_days(new(42, 2, (30, 28)), 30, True)
    focus = next(p for p in state['offseason']['result']['players']
                 if p['role']=='P' and p['league']=='first')
    player_id = focus['id']
    state['focus'] = player_id
    focus['ability'].update(skill=[90.]*3, talent=[95.]*3, age=24, quick=44, stamina=70)
    focus['injured_until'] = 0
    focus['records'].setdefault('2027:first', {}).update(SB=18, CS=2)
    candidates = [s for s in range(50) if Random(f'annual-project:{s}:2027:{player_id}').random()<.40]
    for seed in candidates:
        state['seed'] = seed
        found = next((p for p in pending(state,player_id) if p['event']=='pickoff_specialization'),None)
        if found:
            break
    assert found is not None
    original = deepcopy(state)
    assert pending(state,player_id) == pending(deepcopy(state),player_id)
    accepted = choose(state,player_id,found['key'],'accept')
    declined = choose(state,player_id,found['key'],'decline')
    assert state == original
    for s in (accepted,declined):
        for proposal in pending(s,player_id):
            s['offseason']['choices'][proposal['key']]='decline'
    year_yes = finish(accepted,player_id)
    year_no = finish(declined,player_id)
    assert year_yes == finish(deepcopy(accepted),player_id)
    yes = next(p['ability'] for p in year_yes['players'] if p['id']==player_id)
    no = next(p['ability'] for p in year_no['players'] if p['id']==player_id)
    assert yes['quick']-no['quick']==2 and abs(yes['stamina']-no['stamina']+2)<1e-8


if __name__ == '__main__':
    direct_choices()
    offline_transaction()
    print('PASS 60 catalog definitions, four annual choices, concrete effects and exact replay')
