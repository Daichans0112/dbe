"""Cross-world RNG domains and exact checkpoint replay."""
from contextlib import redirect_stdout
from io import StringIO
import json
from hashlib import sha256
from types import SimpleNamespace

from awakening import awakening_key
from checkpoint import new
from daily_checkpoint import advance_days
from offseason import finish
from world_random import origin, player_stream, stream_seed, version


def main():
    p=SimpleNamespace(id=326,ability={'profile':{'birth_year':2010}})
    seeds=(3109,3119,3121)
    assert awakening_key(p,2032,22)=='DBE-awake-v2:326:2032:2010'
    assert len({awakening_key(p,2032,22,seed) for seed in seeds})==3
    assert len({stream_seed(seed,'match',year,league) for seed in seeds
                for year in (2027,2028) for league in ('first','farm')})==12
    for key in ('DBE-latent-v1:326','DBE-teaching:326','DBE-catching:326','DBE-maintenance:326:2010'):
        assert len({player_stream(key,{'world_seed':seed}).random() for seed in seeds})==3
    assert origin({'seed':3109}) is None
    try:
        version({'rng_version':4})
    except ValueError:
        pass
    else:
        raise AssertionError('unknown version accepted')
    for rng_version in (2,3):
        initial=new(3109,2,(30,24),rng_version=rng_version)
        if rng_version==2:
            initial.pop('rng_version')
            initial.pop('retirement_policy')
        with redirect_stdout(StringIO()):
            whole=finish(advance_days(initial,30,True))
            half=advance_days(initial,12,True)
            half=json.loads(json.dumps(half))
            split=finish(advance_days(half,18,True))
        assert whole==split
        assert all(('world_seed' in p['ability'])==(rng_version==3) for p in whole['players'])
        assert version(whole)==rng_version
        if rng_version==2:
            with redirect_stdout(StringIO()):
                old=finish(advance_days(whole,30,True))
            fingerprint=sha256(json.dumps(old,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            assert fingerprint=='07180397f60050ae598898a1680369f4270c05755f45cae6a12aea56c2b0fe93'
    print('PASS world streams, legacy mode, RNG validation and exact split replay')

if __name__=='__main__':
    main()
