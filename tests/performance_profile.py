"""Profile identical standard policy-2 checkpoints across engine revisions."""
import argparse
import cProfile
from contextlib import redirect_stdout
import gzip
import hashlib
import json
import os
from pathlib import Path
import pstats
import resource
import sys
from statistics import median
from time import perf_counter, process_time

from browser_bridge import Bridge
from simulation_lab import advance_season


def operation(bridge, action):
    return bridge.act(action)


def season(bridge):
    advance_season(bridge, bridge.act)


def timed(fn):
    start = perf_counter()
    result = fn()
    return round(perf_counter()-start, 6), result


def inspect(raw, repeats, profile_enabled=True):
    runs = []
    for _ in range(repeats):
        load, state = timed(lambda: json.loads(raw))
        bridge = Bridge()
        restore, _ = timed(lambda: bridge.restore({'auto': raw}))
        view, _ = timed(bridge.view)
        write, encoded = timed(lambda: json.dumps(state, allow_nan=False))
        compress, blob = timed(lambda: gzip.compress(encoded.encode(),mtime=0))
        expand, decoded = timed(lambda: gzip.decompress(blob))
        assert decoded == encoded.encode()
        cpu=process_time()
        day,_=timed(lambda:operation(bridge,dict(op='advance',days=1)))
        day_cpu=process_time()-cpu
        bridge.restore({'auto':raw})
        cpu=process_time()
        week, _ = timed(lambda: operation(bridge, dict(op='advance', days=7)))
        week_cpu=process_time()-cpu
        bridge.restore({'auto':raw})
        cpu=process_time()
        annual, _ = timed(lambda: season(bridge))
        runs.append(dict(load=load, restore=restore, view=view, dump=write, gzip=compress,
                         gunzip=expand, day=day, day_cpu=day_cpu, week=week, annual=annual, week_cpu=week_cpu,
                         annual_cpu=process_time()-cpu,gzip_bytes=len(blob)))
    measurements=dict(bytes=len(raw.encode()),trials=runs,
                      medians={k:median(r[k] for r in runs) for k in runs[0]},
                      next_sha256=hashlib.sha256(bridge.slots['auto'].encode()).hexdigest(),
                      peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if not profile_enabled:
        return measurements
    bridge = Bridge()
    bridge.restore({'auto':raw})
    profile = cProfile.Profile()
    profile.enable()
    season(bridge)
    profile.disable()
    stats = pstats.Stats(profile)
    modules = {}
    for (filename, _, name), (primitive, calls, own, cumulative, _) in stats.stats.items():
        key = Path(filename).name
        module = modules.setdefault(key, {'own_seconds':0.,'calls':0})
        module['own_seconds'] += own
        module['calls'] += calls
    functions = [dict(file=Path(k[0]).name, line=k[1], function=k[2], calls=v[1],
                      self_seconds=v[2], cumulative_seconds=v[3])
                 for k,v in sorted(stats.stats.items(), key=lambda item:-item[1][3])[:55]]
    assert hashlib.sha256(bridge.slots['auto'].encode()).hexdigest()==measurements['next_sha256']
    return dict(measurements,profiled_seconds=stats.total_tt,functions=functions,modules=modules)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('report',type=Path)
    parser.add_argument('--years',type=int,nargs='+',default=[1,10,30,50])
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--generate',action='store_true')
    parser.add_argument('--skip-profile',action='store_true')
    parser.add_argument('--resume',type=Path,help='Continue generation from a raw checkpoint')
    args=parser.parse_args()
    args.directory.mkdir(parents=True,exist_ok=True)
    measurements={}
    with open(os.devnull,'w') as sink, redirect_stdout(sink):
        if args.generate:
            bridge=Bridge()
            if args.resume:
                bridge.restore({'auto':args.resume.read_text()})
                if bridge.state.get('offseason') or bridge.state.get('partial'):
                    raise ValueError('resume requires a completed year-end checkpoint')
            else:
                bridge.act(dict(op='new',seed=509,role='P'))
                # UUID is save identity only. Pin it for reproducible slot hashes.
                bridge.state['career_instance']='performance-seed-509'
            for y in range(len(bridge.state['history'])+1,max(args.years)+1):
                seconds,_=timed(lambda:season(bridge))
                if y in args.years:
                    target=args.directory/f'{y}.json'
                    pending=target.with_suffix('.tmp')
                    pending.write_text(bridge.slots['auto'])
                    pending.replace(target)
                print(y,seconds,file=sys.stderr,flush=True)
        else:
            for y in args.years:
                measurements[y]=inspect((args.directory/f'{y}.json').read_text(),args.repeats,not args.skip_profile)
                args.report.write_text(json.dumps(measurements,indent=2)+'\n')

if __name__=='__main__':
    main()
