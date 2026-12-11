"""Versioned event variety preserves priority, replay, and the existing catalog."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from unittest.mock import patch

from checkpoint import new
from daily_checkpoint import advance_days
from season_events import offer, selection_seed


def main():
    p=dict(id=17, role='B', league='farm', fatigue=0,
           ability=dict(age=22,skill=[60]*3,talent=[68]*3,apt={'C':65},catching=60,speed=42))
    tactic=lambda *args:[('secondary_position',{'position':'2B'})]
    with patch('season_events.offer_candidates',side_effect=tactic):
        assert offer(p,40,2028,expanded=True)['kind']=='farm_catcher'
        cases={offer(p,40,2028,expanded=True,world_seed=seed)['kind'] for seed in range(32)}
        assert cases=={'farm_catcher','running_adjustment','secondary_position'}
        before=deepcopy(p)
        assert offer(p,40,2028,expanded=True,world_seed=42)==offer(p,40,2028,expanded=True,world_seed=42)
        assert p==before
        row=dict(p,fatigue=23)
        assert offer(row,40,2028,expanded=True,world_seed=42)['kind']=='recovery'
        row=dict(p,injured_until=430)
        assert offer(row,40,2028,expanded=True,world_seed=42)['kind']=='recovery'
        row=deepcopy(p)
        row['ability']['season_event_log']=[dict(kind='recovery',year=2027,accepted=True,absolute_day=30)]
        assert offer(row,40,2028,expanded=True,world_seed=42)['kind']=='return_to_field'

    assert selection_seed({'seed':42}) is None
    for version in (1,2):
        state=new(42,2,(72,60),event_selection_version=version)
        with redirect_stdout(StringIO()):
            full=advance_days(state,71,True)
            saved=advance_days(state,40,True)
            restored=json.loads(json.dumps(saved))
            split=advance_days(restored,31,True)
        assert full==split
    print('PASS selection diversity, health/chain priority and exact split replay')

if __name__=='__main__':
    main()
