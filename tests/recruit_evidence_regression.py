"""Probe evidence denominators, supported contexts, and persisted provenance."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from browser_bridge import Bridge
from checkpoint import new
from daily_checkpoint import advance_days
from recruit_evidence import measured_recruit, SAMPLE_ID
from recruit_rarity_audit import audit


def main():
    small=audit(list(range(4400,4450)),2,(36,30))
    assert all(v['denominator']==(200 if v['role']=='any' else 100) for v in small['predicates'].values())
    for seed in range(1,201):
        with redirect_stdout(StringIO()):
            s=advance_days(new(seed),1,True)
        rookies=[p for p in s['partial']['players'] if p['ability']['profile']['entry_route']!='不明']
        for role in ('B','P'):
            p=next(p for p in rookies if p['role']==role)
            evidence=measured_recruit(p,12,(143,120))
            if evidence:break
        else:continue
        break
    else:raise AssertionError('No matching recruit in sample')
    assert measured_recruit(p,2,(143,120))==[]
    assert measured_recruit(p,12,(36,30))==[]
    assert all(x['method']==SAMPLE_ID and 0<x['count']<=x['sample'] for x in evidence)
    pitcher=deepcopy(p)
    pitcher['role']='P'
    pitcher['ability'].update(stamina=85, arm=30)
    pitcher['ability']['skill'][2]=35
    sample=next(x for x in measured_recruit(pitcher,12,(143,120))
                if x['predicate']=='high_stamina_low_control')
    assert (sample['count'],sample['sample'])==(5,600)
    pitcher['role']='B'
    assert all(x['predicate']!='high_stamina_low_control'
               for x in measured_recruit(pitcher,12,(143,120)))
    b=Bridge()
    view=b.act(dict(op='new',seed=seed,role=role))
    assert view['notifications'][0]['event']['rarity_evidence']==evidence
    b.act(dict(op='ack_notices',ids=[view['notifications'][0]['id']]))
    clone=Bridge()
    clone.restore(b.slots)
    assert clone.archive()[0]['moments'][0]['event']['rarity_evidence']==evidence
    print(json.dumps(dict(seed=seed,role=role,evidence=evidence,small=small),ensure_ascii=False))


if __name__=='__main__':
    main()
