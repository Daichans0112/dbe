"""Shared research budget, optional secondary map, and save evidence."""
from hashlib import sha256
import json
from math import fsum


def use_budget(ability, year, amount, limit):
    ledger = ability.get('development_practice', {})
    used = ledger['used'] if ledger.get('year') == year else 0.
    if not 0 <= amount <= limit-used+1e-9:
        raise ValueError('research practice exceeded the annual allowance')
    ability['development_practice'] = dict(year=year, used=min(limit,used+amount))


def commit_primary(state, gains):
    for axis, gain in gains.items():
        state[axis] += gain
    return fsum(gains.values())


def checkpoint_hash(state):
    # Only the UI instance identifier is independently randomized at new game.
    raw = json.dumps({k:v for k,v in state.items() if k!='career_instance'},
                     sort_keys=True,separators=(',',':'),allow_nan=False)
    return sha256(raw.encode()).hexdigest()


# Research-only secondary sensitivities, derived from the actual menu content.
# dur uses the native standardized rating, not the 0..100 ability scale.
SECONDARIES = {
    ('B', 0): {'adaptation': .01},
    ('B', 1): {'dur': .003},
    ('B', 2): {'adaptation': .025, 'innovation': .02},
    ('B', 3): {'aptitude': .025},
    ('P', 0): {'dur': .003},
    ('P', 1): {'innovation': .02},
    ('P', 2): {'adaptation': .015},
    ('P', 3): {'adaptation': .02, 'innovation': .025},
}
