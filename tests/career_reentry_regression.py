"""Playable unsigned career, cap/roster integrity and deterministic re-entry."""
from contextlib import redirect_stdout
import io
import json
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from contracts import contract, room
from offseason import pending


def until_market(bridge):
    while not bridge.state.get('offseason'):
        offer=bridge.state.get('season_offer')
        bridge.step(dict(op='choose',key=offer['key'],decision='decline') if offer
                    else dict(op='advance',days=200))


def finish(bridge):
    while pending(bridge.state,bridge.state['focus']):
        choice=pending(bridge.state,bridge.state['focus'])[0]
        bridge.step(dict(op='choose',key=choice['key'],decision='decline'))
    bridge.step(dict(op='finish'))


def player(bridge):
    return next(p for p in current_players(bridge.state) if p['id']==bridge.state['focus'])


def restore(bridge):
    copy=Bridge()
    copy.restore({'auto':json.dumps(bridge.state)},present=False)
    return copy


def run(policy):
    bridge=Bridge()
    bridge.step(dict(op='new',seed=509,teams=2,games=(36,30),economy_policy=policy))
    focus=bridge.state['focus']
    key=str(focus)
    guarantee=contract(focus,player(bridge)['club'],2027,32,3,'reserve')
    bridge.state['economy']['active'][key]=guarantee
    with patch('career.exit_probabilities',side_effect=lambda p,*_,**__: (0,int(p.id==focus))):
        until_market(bridge)
    assert bridge.view()['contracts']['pending'] and bridge.view()['contracts']['can_continue']
    assert not bridge.view()['contracts']['options']
    retire=restore(bridge)
    retire.step(dict(op='market_decision',decision='retire'))
    finish(retire)
    assert player(retire)['league']=='retired'
    assert guarantee in retire.state['economy']['dead']

    bridge.step(dict(op='market_decision',decision='continue'))
    carried=restore(bridge)
    finish(bridge)
    finish(carried)
    assert bridge.state==carried.state
    assert player(bridge)['league']=='unsigned' and key not in bridge.state['economy']['active']
    assert bridge.archive()[0]['league']=='unsigned'
    assert bridge.view()['contracts']['guarantees']==[dict(club=guarantee['club'],start=2028,end=2029,salary=32)]
    assert guarantee in bridge.state['economy']['dead']
    assert len(bridge.state['economy']['active'])==104
    records=player(bridge)['records'].copy()
    age=player(bridge)['ability']['age']
    candidate=next(p for p in current_players(bridge.state)
                   if p['league']=='farm' and p['role']==player(bridge)['role'] and p['club']!=player(bridge)['club'])
    player(bridge)['ability']['skill']=[96.]*3
    bridge.step(dict(op='market_auto',enabled=True))
    with patch('career.exit_probabilities',side_effect=lambda p,*_,**__: (0,int(p.id==candidate['id']))):
        until_market(bridge)
    assert player(bridge)['records']==records
    assert bridge.view()['contracts']['pending'], 're-entry must pause even under delegation'
    offers=bridge.view()['contracts']['options']
    assert offers and offers[0]['club']==candidate['club']
    choose=restore(bridge)
    choose.step(dict(op='market_decision',decision='continue'))
    finish(choose)
    assert player(choose)['league']=='unsigned' and key not in choose.state['economy']['active']

    returned=restore(bridge)
    for controller in (bridge,returned):
        controller.step(dict(op='market_decision',decision=offers[0]['slot']))
        finish(controller)
    assert bridge.state==returned.state
    assert player(bridge)['id']==focus and player(bridge)['club']==candidate['club']
    assert player(bridge)['ability']['age']==age+1 and player(bridge)['records']==records
    assert guarantee in bridge.state['economy']['dead']
    assert bridge.state['economy']['earnings']['2028']==dict(salary=0,guarantee=32)
    assert len(bridge.state['economy']['active'])==104
    assert min(room(bridge.state['economy'],2029).values())>=0
    assert any(e.get('id')==focus and e['event']=='market_return' for e in bridge.state['events'])

    # A signed contract alone does not constitute a return to competitive play.
    comeback = lambda c: [e for e in c.state['events'] if e['event']=='match_competitive_return']
    assert not comeback(bridge)
    bridge.step(dict(op='advance',days=7))
    returned.step(dict(op='advance',days=7))
    assert bridge.state==returned.state
    played=comeback(bridge)
    assert len(played)==1 and played[0]['id']==focus and played[0]['signed_year']==2028
    assert 1<=played[0]['day']<=7 and played[0]['year']==2029
    assert any(m['event']==played[0] for m in bridge.archive()[0]['moments'])
    return bridge


if __name__=='__main__':
    with redirect_stdout(io.StringIO()):
        for policy in (2,3):
            run(policy)
    print('Unsigned selection, preserved guarantees, repeat attempt, deterministic return and delegation stop passed')
