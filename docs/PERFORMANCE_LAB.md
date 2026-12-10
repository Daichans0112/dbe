# DBE performance verification
Use Python 3.12 with NumPy and SciPy. Browser checks additionally use Playwright and Chromium. The authoritative source is engine_bundle.json. Extract into a clean directory:
```sh
mkdir -p /tmp/dbe-engine
python - <<'PY'
import json
from pathlib import Path
for name, source in json.loads(Path('engine_bundle.json').read_text()).items():
    Path('/tmp/dbe-engine', name).write_text(source)
PY
export PYTHONPATH=/tmp/dbe-engine
```

| Level | Scope | Example |
| --- | --- | --- |
| L1 | Production player, growth, health, retention and valuation functions | `python tests/simulation_lab.py sample recruit --trials 100000` |
| L2 | Contract/club budget and staged market integration | `python tests/simulation_lab.py sample market --trials 50 --fa-players 12` |
| L3 | Real world actions without views, browser transport or per-action autosaves | `python tests/simulation_lab.py world --seeds 509 510 --workers 2 --years 10 --output worlds.csv` |
| L4 | Real Worker, IndexedDB, service worker and displayed UI | `python tests/browser_release_walkthrough.py --system-chromium` |

Sample help lists seed, age, role, position, skills, WAR, prior opportunities (games and outs), injury assumptions, scouting and availability. `growth --technique` adds the actual production research function on a weekly schedule. Growth uses real annual development and awakening but skips league games. Health reports an independent exposure sample. Averages use all trials as denominator. The market probe reuses a fixed roster, changes market seeds, and can give a chosen number of players synthetic FA service. These models are isolation probes. Neither synthetic trials nor shortened calendars measure incidence in a full career.

World options include league calendar, club count, economy policy, focus role and a fixed choice policy for coaching/annual decisions. Market decisions are delegated. The game action path and notification logic are shared with the browser. The runner can continue to observe the world after the focus retires. This ability exists in the verification driver. The game UI retains its retirement flow. Use `--stats roster` or `--stats events` to limit reporting. JSON contains an array of season records. CSV stores nested data as JSON in a field. Each timing excludes optional checkpoint writing. Seasonal internal snapshot normalization is still part of the current production engine.

`--checkpoints /tmp/dbe-saves --checkpoint-every 10` writes atomic year-end checkpoints. Resume with `--resume /tmp/dbe-saves/seed-509-season-10.json --years 30`. Existing browser slot backups can be used as input. For controlled outliers, `--inject fixture.json` accepts a player ID, ability overrides and optional record overrides. For example:
```json
{"id":326,"ability":{"age":39,"skill":[96,98,100]},"records":{"2027:first":{"G":30,"O":540,"K":220,"R":38}}}
```
Injection applies once to the selected checkpoint. Choose an ID present in that world. The default initializes a standard 12-club, 143/120-day season with seed 509. Checkpoint identity (UUID) may differ between independently created careers. For exact replay start with the same checkpoint and decisions.

## Comparable measurements
```sh
python tests/performance_profile.py /tmp/checkpoints ignored.json --generate --years 1 10 30 50
python tests/performance_profile.py /tmp/checkpoints results.json --years 1 10 30 50 --repeats 2
python tests/browser_performance.py . /tmp/checkpoints/10.json --repeats 2
```
Generate reference checkpoints with the baseline engine in `PYTHONPATH`, then profile both versions against those files. The profiler labels a checkpoint by the number of seasons already completed. The profiled transition runs the following season. Compare `next_sha256` before comparing timing. Function cumulative times overlap. For totals by module use the exclusive `modules.*.own_seconds`. Peak RSS is per profiling process and is not a per-function allocation estimate. Browser metrics include observed restore/read, engine round trip, slot transfer, writes, main-thread long tasks and synchronous tab work. Disk attachment and CDN noise affect timings.

Generate the handoff ZIP with `python tests/simulation_lab.py package /tmp/dbe-performance-lab.zip`. It contains the actual engine Python source, these commands and bounded samples. In the unpacked archive set `PYTHONPATH=engine`. The optional L4 script in the Git repository uses the web assets from the checked-out revision.

Extend the same raw baseline checkpoint without replaying completed seasons:
```sh
python tests/performance_profile.py /tmp/checkpoints ignored.json --generate --resume /tmp/checkpoints/30.json --years 50
```
Generate with the original engine revision when its trajectory is the reference. Use `--skip-profile` for uninstrumented wall/CPU time and slot hash only. Use the same input checkpoint and `--repeats 2` or more for paired measurements.

The `Performance Lab package` GitHub Actions workflow publishes a downloadable artifact named `dbe-performance-lab`. Open its run page and pick the artifact, or run `gh run download RUN_ID -R Daichans0112/dbe -n dbe-performance-lab` with repository access. Extract the inner ZIP, install requirements.txt, and set `PYTHONPATH=engine`. Its manifest identifies the source commit and engine bundle SHA-256. If Actions storage is inaccessible, run the same package command from the checked-out commit.

Experimental economics uses `world --economy-policy 3` or `sample market --economy-policy 3 --fa-players 12`. The default remains policy 2. Use `python tests/phasec_audit.py CHECKPOINT ...` for selected snapshots and `python tests/economy_policy3_regression.py --trials 1000` for bounded archetype samples.
