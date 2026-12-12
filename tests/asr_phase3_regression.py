"""Verify neutral projections and the no-op control against pristine r12m."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from asr_phase3_model import field_input, mix_quality, project, validate_overrides


def verify_projections():
    ability={'skill':[30.,80.,100.], 'talent':[60.,85.,110.]}
    snapshot=json.dumps(ability)
    for role in ('B','P'):
        assert project(ability,role,'legacy') is ability
        assert project(ability,role,'split')['skill']==ability['skill']
        assert project(ability,role,'compact')['skill']!=ability['skill']
    assert project(ability,'B','split',{'bat_control':65,'coverage':35})['skill'][0]==56
    assert project(ability,'P','split',{'velocity_kmh':153,'deception':50})['skill'][0]==59
    pitches=[dict(quality=70,share=.65),dict(quality=45,share=.35)]
    profile=project(ability,'P','split',{'pitch_mix':pitches})
    assert profile['skill']==[30.,61.25,100.]
    assert mix_quality(pitches+[dict(quality=150,share=0)])==61.25
    assert json.dumps(ability)==snapshot
    for invalid in ({'movement':65,'pitch_mix':pitches},{'pitch_mix':[pitches[0]]},
                    {'velocity_kmh':float('nan')},{'strikeout':70}):
        try:
            validate_overrides('P','split',invalid)
        except ValueError:
            continue
        raise AssertionError(f'invalid profile accepted: {invalid}')
    assert field_input(65,30,'legacy')==30
    assert field_input(65,55,'blend')==60
    assert field_input(70,0,'realization')==35
    assert field_input(70,70,'realization')==field_input(70,100,'realization')==70


def verify_replay():
    runner=Path(__file__).with_name('asr_phase3_run.py')
    with TemporaryDirectory() as work:
        def execute(name, *flags):
            output=Path(work)/name
            subprocess.run([sys.executable,str(runner),'--seeds','9671','--contexts','SS','starter',
                            '--teams','2','--games','18','--farm-games','14',
                            '--output',str(output),*flags],check=True)
            return json.loads(output.read_text())['rows']

        original=execute('original.json','--pristine')
        shimmed=execute('shimmed.json','--cases','legacy','b-split','p-split')
        for expected in original:
            comparable=[row for row in shimmed if row['context']==expected['context']]
            assert len(comparable)==3
            for row in comparable:
                for key in ('result_sha256','values','batting_pitching_ledger','contract','league'):
                    assert row[key]==expected[key],(row['case'],row['context'],key)


if __name__=='__main__':
    verify_projections()
    verify_replay()
    print('ASR 3: 2/3/4 axes, pitch substitution, realization bounds and pristine replay passed')
