"""Compare real view-producing actions and the same transport-free actions."""
from contextlib import redirect_stdout
import io
import json
from unittest.mock import patch

from browser_bridge import Bridge
from contract_market_regression import checkpoint
from simulation_lab import advance_season


def run():
    state=checkpoint()
    state['economy_policy']=2
    before={'auto':json.dumps(state)}
    browser=Bridge()
    headless=Bridge()
    browser.restore(before)
    with patch.object(headless,'view',side_effect=AssertionError('headless composed a view')):
        headless.restore(before,present=False)
        for _ in range(2):
            advance_season(browser,browser.act)
            advance_season(headless,headless.step)
            assert browser.state==headless.state
            assert browser.slots['auto']==json.dumps(headless.state,allow_nan=False)
            assert headless.slots=={}
    print('Headless replay equivalent: two worlds paths, two seasons, state/events/slot bytes')


if __name__=='__main__':
    with redirect_stdout(io.StringIO()) as capture:
        run()
    print(capture.getvalue().splitlines()[-1])
