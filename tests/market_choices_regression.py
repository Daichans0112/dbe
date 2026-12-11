"""Policy 2 clearing, reserved branches and policy 1 replay."""
from copy import deepcopy
import json
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from contract_market import projection, validate_stage
from contracts import contract, room, validate
from contract_market_regression import checkpoint
from daily_checkpoint import advance_days
from player_store import Player


def fixture(policy=2, request=False, split=False, delegate=False):
    state = checkpoint()
    state['economy_policy'] = policy
    if delegate:state['market_auto']=True
    players = current_players(state)
    p, q = [next(p for p in players if p['club']==c and p['role']=='B' and p['league']=='first') for c in (0,1)]
    p['ability']['skill'] = [97.,97.,97.]
    q['ability']['skill'] = [53.,53.,53.]
    state['focus'] = p['id']
    if request:
        state['transfer_request'] = True
    else:
        state['economy']['service'][str(p['id'])] = 6
    state['economy']['service'][str(q['id'])] = 6
    with patch('career.exit_probabilities', return_value=(0,0)):
        if not split:
            return advance_days(state,36,True)
        for days in [7,7,7,7,7]:
            state=advance_days(json.loads(json.dumps(state)),days,True)
        return state


def handle(book):
    while book.view()['choices']:
        e=book.view()['choices'][0]
        book.act(dict(op='choose',key=e['key'],decision='decline'))
    return book.act(dict(op='finish'))


def loaded(staged):
    b=Bridge()
    b.restore({'auto':json.dumps(staged)})
    return b


def choices_and_reload():
    staged=fixture()
    assert staged==fixture(split=True)
    focus=str(staged['focus'])
    plan=staged['offseason']['market']
    proposals=plan['options']
    assert len({o['club'] for o in proposals})==2, proposals
    assert plan['multiple_candidates']>=1
    before={p['id']:p['ability']['age'] for p in current_players(staged)}
    manual=loaded(staged)
    assert manual.view()['contracts']['pending']
    try:
        manual.act(dict(op='finish'))
    except ValueError:
        pass
    else:
        raise AssertionError('unresolved market was finalized')
    alternate=next(o for o in proposals if o['slot']!=plan['default'])
    expected=projection(plan,alternate['slot'])
    manual.act(dict(op='market_decision',decision=alternate['slot']))
    for action in (dict(op='market_retire'),dict(op='market_decision',decision='auto')):
        saved = dict(manual.slots)
        try:
            manual.act(action)
        except ValueError:
            assert manual.slots==saved
        else:
            raise AssertionError('accepted a second market decision')
    reloaded=Bridge()
    assert reloaded.restore(manual.slots)==manual.view()
    result=handle(reloaded)
    assert result['player']['club']==alternate['club']
    assert result['contracts']['current']==expected['terms'][focus]
    assert result['contracts']['earnings']['2027']['salary']==staged['economy']['active'][focus]['salary']
    for p in current_players(reloaded.state):
        if p['id'] in before:
            assert p['ability']['age']==before[p['id']]+(p['league']!='retired')
    validate(reloaded.state['economy'],[Player(**p) for p in current_players(reloaded.state)],2028,2)

    auto=loaded(staged)
    auto.act(dict(op='market_decision',decision='auto'))
    automatic=handle(auto)
    assert automatic['contracts']['current']==plan['terms'][focus]
    delegated=loaded(fixture(delegate=True))
    assert not delegated.view()['contracts']['pending']
    handle(delegated)
    assert delegated.state['economy']==auto.state['economy']
    assert delegated.state['events']==auto.state['events']
    decline=loaded(staged)
    decline.act(dict(op='market_decision',decision='decline'))
    assert handle(decline)['player']['league']=='retired'
    assert focus not in decline.state['economy']['active']
    assert len(decline.state['economy']['active'])==104
    declined_book=projection(plan,'decline')
    assert focus not in declined_book['signed']
    assert len(declined_book['signed'].values())==len(set(declined_book['signed'].values()))
    # Corrupt alternate reservations must fail without changing the live save.
    corrupt=deepcopy(staged)
    corrupt['offseason']['market']['branches'][alternate['slot']][focus][1]=10**9
    try:
        reloaded.restore({'auto':json.dumps(corrupt)})
    except ValueError:
        assert reloaded.state['next_year']==2028
    else:
        raise AssertionError('invalid alternate budget accepted')

    request=fixture(request=True)
    market=request['offseason']['market']
    assert market['rights'][str(request['focus'])]=='request'
    assert any(o['club']!=0 for o in market['options'])
    for selection in [None,*market['branches']]:
        assert min(room(projection(market,selection)['economy'],2028).values())>=0

    legacy=loaded(fixture(policy=1))
    assert not legacy.view()['contracts']['pending']
    assert 'branches' not in legacy.state['offseason']['market']
    assert handle(legacy)['contracts']['policy']==1


if __name__=='__main__':
    choices_and_reload()
    print('Policy 2 market choice, refusal, reallocations, budget and reload passed')
