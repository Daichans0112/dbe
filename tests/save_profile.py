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


def profile(seed, teams, games, years, export=None, resume_backup=None):
    if resume_backup is None:
        with redirect_stdout(StringIO()):
            state = advance_days(new(seed, teams, games), 1, True)
        state['focus'] = next(p['id'] for p in state['partial']['players']
                              if p['role'] == 'B' and p['ability']['profile']['entry_route'] != '不明')
    else:
        backup = json.loads(resume_backup.read_text(encoding='utf-8'))
        if backup.get('format') != 'DBE-slots-1':
            raise ValueError('unsupported backup format')
        restored = Bridge()
        restored.restore(backup['slots'])
        state = restored.state
        if state is None or state.get('partial') is not None or state.get('offseason') is not None:
            raise ValueError('resume requires a completed year-end checkpoint')
        games = state['games']
    completed = len(state['history'])
    if years < completed:
        raise ValueError('target world year is before the backup')
    milestones = {1, 5, 10, 20, 30, 50, years}
    for elapsed in range(completed, years + 1):
        turn_ms = None
        if elapsed > completed:
            turn_started = perf_counter()
            with redirect_stdout(StringIO()):
                state = finish(advance_days(state, max(games), True))
            turn_ms = round(1000 * (perf_counter() - turn_started), 1)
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
        started = perf_counter()
        encoded = gzip.compress(detailed, compresslevel=6, mtime=0)
        gzip_encode_ms = 1000 * (perf_counter() - started)
        started = perf_counter()
        decoded = gzip.decompress(encoded)
        gzip_decode_ms = 1000 * (perf_counter() - started)
        assert decoded == detailed
        if export is not None:
            export.mkdir(parents=True, exist_ok=True)
            path = export / f'season-{elapsed}.json'
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(dict(format='DBE-slots-1', slots={'auto': detailed.decode()})), encoding='utf-8')
            temporary.replace(path)
        components = {k: len(json.dumps(state.get(k), ensure_ascii=False, separators=(',', ':')).encode())
                      for k in ('players', 'events', 'history', 'notifications')}
        print(json.dumps(dict(seasons=elapsed, players=len(state['players']),
                              season_advance_ms=turn_ms, component_bytes=components,
                              slot_bytes=len(detailed), gzip_slot_bytes=len(encoded),
                              gzip_encode_ms=round(gzip_encode_ms, 1), gzip_decode_ms=round(gzip_decode_ms, 1),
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
    parser.add_argument('--resume-backup', type=Path, help='Start at a completed year-end backup')
    args = parser.parse_args()
    profile(args.seed, args.teams, args.games, args.years, args.export, args.resume_backup)
