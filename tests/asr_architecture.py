"""Research ability primitives and PLM budget interface, independent of DBE saves."""
from hashlib import sha256
from math import fsum, isfinite
from random import Random

# Pitch velocity uses rating units here. The conversion to km/h is presentation only.
# Responses are loading weights in product rating units, not additional abilities.
AXES = {
    'B': ('bat_control', 'pitch_recognition', 'impact', 'zone_judgment', 'gap_contact'),
    'P': ('velocity', 'breaking_quality', 'pitchcraft', 'command', 'contact_management'),
}
NAMES = dict(
    bat_control='バット操作', pitch_recognition='球への対応', impact='打球の強さ',
    zone_judgment='ゾーン判断', gap_contact='長打コースへの打ち分け',
    velocity='球速', breaking_quality='変化球の質', pitchcraft='投球術',
    command='制球', contact_management='高さの投げ分け',
)
# A five-axis hypothesis. Adjacent skills may share a response without their
# derived K/H scores ever being fed back as a second ability.
RESPONSES = {
    'B': ((.70, .30, 0, 0, 0), (.20, .80, 0, 0, 0), (0, 0, 1, 0, 0),
          (0, 0, .40, 0, .60), (0, .15, 0, .85, 0)),
    'P': ((.45, .25, .30, 0, 0), (.40, .15, .10, 0, .35),
          (.10, .20, .20, 0, .50), (0, 0, .15, .85, 0)),
}
# Percent weights sum to 100. Secondary rates are additive per primary unit.
PRACTICE = {
    'B': {
        'ミート・対応': ((48, 25, 7, 12, 8), {'learning': .04}),
        '打球強化・加速': ((16, 9, 52, 5, 18), {'speed': .03}),
        '打席アプローチ': ((13, 28, 8, 43, 8), {'learning': .06}),
        '守備・走塁と打ち分け': ((15, 12, 12, 11, 50), {'field': .05, 'catching': .03, 'arm': .02, 'speed': .04}),
    },
    'P': {
        '投球動作': ((49, 10, 15, 19, 7), {'stamina': .04}),
        '変化球': ((10, 52, 17, 12, 9), {'learning': .04}),
        '制球・クイック': ((10, 12, 19, 49, 10), {'quick': .05}),
        '配球・打球管理': ((7, 14, 35, 15, 29), {'learning': .06, 'recovery': .04}),
    },
}


def generate(core, role, seed, player_id, spread=8, cohort=0):
    """Split the original signal with independently seeded, centered contrasts."""
    key = f'asr-architecture-v1:{seed}:{cohort}:{player_id}:{role}'.encode()
    rng = Random(int.from_bytes(sha256(key).digest()[:8], 'big'))
    baseline = ([core[0], core[0], core[1], core[2], core[1]] if role == 'B'
                else [core[0], core[1], core[0], core[2], core[1]])
    contrast = [rng.gauss(0, spread) for _ in baseline]
    # Center using each primitive's contribution to the competitive channels.
    raw = dict(zip(AXES[role], (base+delta for base, delta in zip(baseline, contrast))))
    center = (fsum(equivalent_core(role, raw))-fsum(core))/3
    return dict(zip(AXES[role], (base+delta-center for base, delta in zip(baseline, contrast))))


def responses(role, skills):
    return tuple(fsum(w*skills[k] for k, w in zip(AXES[role], row)) for row in RESPONSES[role])


def equivalent_core(role, skills):
    """Equal weight for each of the three legacy skill groups at the adapter."""
    a, b, c, d, *e = responses(role, skills)
    return ((a+b)/2, (c+d)/2, e[0]) if role == 'B' else (a, (b+c)/2, d)


def allocate(role, menu, primary_budget, room=None, *, variant=None):
    """PLM owns the earned dose and natural growth. ASR only allocates one dose."""
    if not isfinite(primary_budget) or primary_budget < 0:
        raise ValueError('primary budget must be finite and nonnegative')
    weights, secondary = PRACTICE[role][menu]
    primary = {key: primary_budget*weight/100 for key, weight in zip(AXES[role], weights)}
    for key, recipients in VARIANTS.get(variant, {}).get(role, {}).items():
        points = primary.pop(key)
        for src, share in recipients.items():
            primary[src] += points*share
    if room is not None:
        if set(room) != primary.keys() or any(not isfinite(v) or v < 0 for v in room.values()):
            raise ValueError('room must contain finite nonnegative headroom for every primitive')
        primary = {key: min(value, room[key]) for key, value in primary.items()}
    return {'primary': primary, 'secondary': {key: primary_budget*w for key, w in secondary.items()},
            'unspent_primary': primary_budget-fsum(primary.values())}


def field_range(range_rating, proficiency):
    """Proficiency attenuates coverage only. Catching and arm are separate."""
    return range_rating*(.5+.5*min(1, max(0, proficiency/70)))


# Variant keys select a research-only mapping. The default allocate signature
# and original primitives remain compatible with the already archived trials.
VARIANTS = {
    'bat4-pitch5': {'B': {'gap_contact': {'bat_control': .65, 'impact': .35}}, 'P': {}},
    'bat5-pitch4': {'B': {}, 'P': {'contact_management': {'command': .65, 'pitchcraft': .35}}},
    'bat5-pitch4-height': {'B': {}, 'P': {'pitchcraft': {'breaking_quality': .65, 'command': .35}}},
    'bat4-pitch4': {
        'B': {'gap_contact': {'bat_control': .65, 'impact': .35}},
        'P': {'contact_management': {'command': .65, 'pitchcraft': .35}},
    },
    'bat5-pitch3': {
        'B': {},
        'P': {'pitchcraft': {'breaking_quality': .70, 'command': .30},
              'contact_management': {'command': .755, 'breaking_quality': .245}},
    },
}


def variant_inputs(role, variant):
    return tuple(k for k in AXES[role] if k not in VARIANTS.get(variant, {}).get(role, {}))


def expanded(role, variant, values):
    derived = VARIANTS.get(variant, {}).get(role, {})
    return dict(values, **{key: fsum(values[src]*ratio for src, ratio in weights.items())
                           for key, weights in derived.items()})


def generate_variant(core, role, seed, player_id, spread, variant):
    source = generate(core, role, seed, player_id, spread)
    values = {k: source[k] for k in variant_inputs(role, variant)}
    baseline = equivalent_core(role, expanded(role, variant, values))
    adjustment = (fsum(core)-fsum(baseline))/3
    return {k: x+adjustment for k, x in values.items()}
