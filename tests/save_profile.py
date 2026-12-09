"""Reproduce long-history save size and actual restore timings on the Python host."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import gzip
import json
from pathlib import Path
import resource
from time import perf_counter

from browser_bridge import Bridge
from checkpoint import new
from daily_checkpoint import advance_days
from offseason import finish


def profile(seed, teams, games, years, export=None):
    with redirect_stdout(StringIO()):
        state = advance_days(new(seed, teams, games), 1, True)
    state['focus'] = next(p['id'] for p in state['partial']['players']
                          if p['role'] == 'B' and p['ability']['profile']['entry_route'] != '不明')
    milestones = {1, 5, 10, 20, 30, 50, years}
    for elapsed in range(1, years + 1):
        turn_started = perf_counter()
        with redirect_stdout(StringIO()):
            state = finish(advance_days(state, max(games), True))
        turn_ms = 1000 * (perf_counter() - turn_started)
        if elapsed not in milestones:
            continue
        started = perf_counter()
        data = json.dumps(state, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        dump_ms = 1000 * (perf_counter() - started)
        probe = Bridge()
        started = perf_counter()
        view = probe.restore({'auto': data})
        restore_ms = 1000 * (perf_counter() - started)
        assert probe.state == state and view['year'] == state['next_year']
        detailed = json.dumps(state, allow_nan=False).encode()
        if export is not None:
            export.mkdir(parents=True, exist_ok=True)
            path = export / f'season-{elapsed}.json'
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(dict(format='DBE-slots-1', slots={'auto': detailed.decode()})), encoding='utf-8')
            temporary.replace(path)
        components = {k: len(json.dumps(state.get(k), ensure_ascii=False, separators=(',', ':')).encode())
                      for k in ('players', 'events', 'history', 'notifications')}
        print(json.dumps(dict(seasons=elapsed, players=len(state['players']),
                              season_advance_ms=round(turn_ms, 1), component_bytes=components,
                              slot_bytes=len(detailed), gzip_slot_bytes=len(gzip.compress(detailed, compresslevel=6, mtime=0)),
                              bytes_utf8=len(data.encode()), dump_ms=round(dump_ms, 1),
                              restore_ms=round(restore_ms, 1),
                              process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),
              flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--teams', type=int, default=2)
    parser.add_argument('--games', type=int, nargs=2, default=[36, 30])
    parser.add_argument('--years', type=int, default=20)
    parser.add_argument('--export', type=Path, help='Write importable backups at measured milestones')
    args = parser.parse_args()
    profile(args.seed, args.teams, args.games, args.years, args.export)
