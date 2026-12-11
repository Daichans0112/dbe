"""Full state equality across advance sizes and real old-engine saves.

Run after extracting engine_bundle.json to PYTHONPATH. The optional legacy source
is a Git revision whose engine_bundle.json generates the original save.
"""

import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter

from browser_bridge import Bridge
from checkpoint import new
from daily_checkpoint import advance_days


def make_start(seed, role):
    state = advance_days(new(seed, teams=2, games=(72, 60)), 1, True)
    player = next(player for player in state["partial"]["players"]
                  if player["role"] == role and player["ability"]["profile"].get("entry_route", "不明") != "不明")
    state["focus"] = player["id"]
    bridge = Bridge()
    bridge.restore({"auto": json.dumps(state)})
    bridge.act({"op": "rest", "days": 3})
    return bridge


def finish_year(bridge, stride):
    choices = 0
    while True:
        view = bridge.view()
        if view["choices"]:
            for option in view["choices"]:
                bridge.act({"op": "choose", "key": option["key"], "decision": "accept"})
                choices += 1
        elif view["offseason"]:
            bridge.act({"op": "finish"})
            return choices
        else:
            bridge.act({"op": "advance", "days": stride})


def replay(seed, role, years):
    timer = perf_counter()
    bulk = make_start(seed, role)
    saved = Bridge()
    saved.restore(json.loads(json.dumps(bulk.slots)))
    decisions = 0
    for _ in range(years):
        with redirect_stdout(StringIO()):
            bulk_choices = finish_year(bulk, 200)
            split_choices = finish_year(saved, 7)
        assert bulk.state == saved.state, (seed, role, bulk.view()["year"])
        assert bulk_choices == split_choices
        decisions += split_choices
        restored = Bridge()
        restored.restore(json.loads(json.dumps(saved.slots)))
        assert restored.state == saved.state
        saved = restored
    assert saved.view()["year"] == 2027 + years
    print(f"PASS replay seed={seed} role={role} years={years} decisions={decisions} "
          f"elapsed={perf_counter() - timer:.2f}s", flush=True)


def verify_legacy(repo, revision):
    raw_bundle = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"{revision}:engine_bundle.json"], text=True
    )
    with tempfile.TemporaryDirectory(prefix="dbe-legacy-") as temp:
        folder = Path(temp)
        for filename, source in json.loads(raw_bundle).items():
            (folder / filename).write_text(source)
        subprocess.run([sys.executable, "-c", """
import json
from pathlib import Path
from browser_bridge import Bridge
for role in ('B', 'P'):
    old = Bridge()
    old.act({'op':'new','role':role,'seed':42})
    old.act({'op':'advance','days':7})
    old.act({'op':'save','slot':'1'})
    Path(f'legacy-{role}.json').write_text(json.dumps(old.slots))
"""], cwd=folder, env={**os.environ, "PYTHONPATH": str(folder)}, check=True)
        for role in ("B", "P"):
            legacy = json.loads((folder / f"legacy-{role}.json").read_text())
            modern = Bridge()
            restored = modern.restore(legacy)
            assert restored["player"]["role"] == role and restored["day"] == 8
            old_state = json.loads(legacy["auto"])
            old_player = next(player for player in old_state["partial"]["players"] if player["id"] == old_state["focus"])
            assert restored["player"]["records"] == old_player["records"]
            modern.act({"op": "rest", "days": 3})
            assert modern.act({"op": "advance", "days": 1})["day"] == 9
            assert modern.act({"op": "load", "slot": "1"})["day"] == 8
            assert modern.view()["player"]["records"] == restored["player"]["records"]
            print(f"PASS legacy revision={revision} role={role} restore_day=8 advance_day=9 reload_day=8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", type=int, default=2)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--legacy-rev")
    args = parser.parse_args()
    for seed, role in ((42, "B"), (101, "P"), (2027, "B"), (911, "P")):
        replay(seed, role, args.years)
    if args.legacy_rev:
        verify_legacy(args.repo, args.legacy_rev)


if __name__ == "__main__":
    main()
