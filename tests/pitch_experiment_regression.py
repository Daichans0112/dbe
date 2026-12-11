"""The optional projection changes real PA outcomes and replays on restore."""
import json
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from checkpoint import new
from daily_checkpoint import advance_days
from match_model import ratings
from pitch_experiment import competitive_rating, display, profile
from simulation_lab import advance_season


def build(pitch, growth=0):
    bridge=Bridge()
    bridge.step(dict(op='new',seed=630,role='P',teams=2,games=(46,40),
                     pitch_experiment=pitch,growth_experiment=growth))
    return bridge


def comparable(s):
    return {key:value for key,value in s.items()
            if key not in ('pitch_experiment','engine','career_instance')}


def neutral(ability, values, match_policy):
    return ratings(values,'P',match_policy)


def run():
    baseline=build(0)
    candidate=build(1)
    with patch('integrated.competitive_rating',neutral),patch('match.competitive_rating',neutral):
        zero=build(1)
        advance_season(zero,zero.step)
    advance_season(baseline,baseline.step)
    assert comparable(zero.state)==comparable(baseline.state)
    assert candidate.state['engine']=='2.22-pitch-exp1-choices1-day0'
    assert candidate.view()['pitch_profile']['pitches'][0]=='フォーシーム'
    assert baseline.view()['pitch_profile'] is None

    checkpoint=json.dumps(candidate.state)
    restored=Bridge()
    restored.restore({'auto':checkpoint},present=False)
    assert restored.view()['pitch_profile']==candidate.view()['pitch_profile']
    assert advance_days(candidate.state,9,True)==advance_days(advance_days(restored.state,3,True),6,True)
    advance_season(candidate,candidate.step)
    advance_season(restored,restored.step)
    assert candidate.state==restored.state
    assert candidate.state['history'][0]['leagues']!=baseline.state['history'][0]['leagues']
    assert build(1,7).state['engine']=='2.22-growth-exp1-pitch-exp1-choices1-day0'

    for pitch,engine in ((0,'2.22-pitch-exp1-choices1-day0'),(1,'2.22-choices1-day0'),(2,'2.22-pitch-exp1-choices1-day0')):
        bad=json.loads(checkpoint)
        bad.update(pitch_experiment=pitch,engine=engine)
        try:
            Bridge().restore({'auto':json.dumps(bad)},present=False)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted mismatched pitch checkpoint')

    try:
        new(rng_version=2,foundation_policy=1,pitch_experiment=1)
    except ValueError:
        pass
    else:
        raise AssertionError('Accepted pitch experiment without world-specific RNG')
    assert profile(631,42)!=profile(632,42)

    pitcher=next(p['ability'] for p in current_players(candidate.state) if p['role']=='P')
    assert display(dict(pitcher,age=42))['velocity'] < display(dict(pitcher,age=26))['velocity']
    assert display(dict(pitcher,age=42))['pitches'] == display(dict(pitcher,age=26))['pitches']
    altered=dict(pitcher,skill=[pitcher['skill'][0]+10,*pitcher['skill'][1:]])
    assert display(altered)['velocity'] > display(pitcher)['velocity']
    assert competitive_rating(pitcher,pitcher['skill'],0)[2]==neutral(pitcher,pitcher['skill'],0)[2]


with redirect_stdout(StringIO()):
    run()
print('Pitch experiment: real PA change, exact zero effect, save, split advance, complete season, shared projection')
