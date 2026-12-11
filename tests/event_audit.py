"""Reproduce the four-world NPC event frequency sample."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from random import Random

from annual_projects import PROJECTS
from awards import evaluate
from career import evolve
from integrated import run
from player_store import Player, Store


def audit(seeds=(42, 91, 303, 1301), years=4):
    counts, accepted, annual, annual_accepted = Counter(), Counter(), Counter(), Counter()
    for seed in seeds:
        store = None
        rng = Random(seed + 999)
        for index in range(years):
            year = 2027 + index
            with redirect_stdout(StringIO()):
                result = run(seed + index, 2, (100, 92), store, year, index * 365)
            store = Store(Player(**p) for p in result['players'])
            for player in store.players.values():
                for record in player.ability.get('season_event_log', []):
                    if record['year'] == year:
                        counts[record['kind']] += 1
                        accepted[record['kind']] += record['accepted']
            awards = evaluate(list(store.players.values()), year, 100,
                              result['standings'], result['field_runs'])
            for event in evolve(store, rng, year, awards['war'], seed=seed, season_days=100):
                if event['event'] in PROJECTS:
                    annual[event['event']] += 1
                    annual_accepted[event['event']] += event['success']
    return dict(seeds=seeds, seasons_per_seed=years, teams=2, games=(100, 92),
                counts=counts, accepted=accepted, annual=annual, annual_accepted=annual_accepted)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2, ensure_ascii=False))
