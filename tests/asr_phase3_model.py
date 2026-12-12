"""Research-only named ability systems with a compatibility projection."""
from math import isfinite

BATTING = {
    'legacy': ('contact', 'power', 'eye'),
    'compact': ('batting_decision', 'power'),
    'split': ('bat_control', 'coverage', 'power', 'approach'),
}
PITCHING = {
    'legacy': ('strikeout', 'suppression', 'control'),
    'compact': ('stuff', 'command'),
    'split': ('velocity_kmh', 'deception', 'movement', 'command'),
}
FIELDING = ('legacy', 'blend', 'realization')

# Research menus group attributes. They do not run or change production training.
TRAINING_GROUPS = {
    'B': {
        'batting': ('legacy and alternative batting inputs',),
        'fielding': ('fielding_range', 'position_fit', 'catching', 'arm'),
        'physical': ('speed', 'durability'),
        'review': ('learning', 'adaptation', 'innovation'),
    },
    'P': {
        'delivery': ('velocity_kmh', 'deception'),
        'repertoire': ('movement', 'pitch_mix'),
        'command': ('command', 'quickness'),
        'conditioning': ('stamina', 'recovery', 'durability'),
    },
}


def initial_profile(ability, role, model):
    """Deterministic bootstrap from existing ratings, with no extra RNG."""
    first, second, third = ability['skill']
    if role == 'B':
        values = {'legacy': (first, second, third),
                  'compact': ((first+third)/2, second),
                  'split': (first, first, second, third)}
        axes = BATTING[model]
    else:
        values = {'legacy': (first, second, third),
                  'compact': ((first+second)/2, third),
                  'split': (146+.35*(first-50), first, second, third)}
        axes = PITCHING[model]
    return dict(zip(axes, values[model]))


def number(value, label):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f'{label} must be finite')
    return value


def validate_overrides(role, model, overrides):
    axes = BATTING[model] if role == 'B' else PITCHING[model]
    allowed=set(axes)
    if (role, model)==('P','split'):
        allowed.add('pitch_mix')
    if not isinstance(overrides,dict) or set(overrides)-allowed:
        raise ValueError(f'invalid {role}/{model} input names, expected {sorted(allowed)}')
    if 'movement' in overrides and 'pitch_mix' in overrides:
        raise ValueError('choose movement or pitch_mix, which both supply the same component')
    for key,value in overrides.items():
        if key=='pitch_mix':
            mix_quality(value)
        else:
            number(value,key)
            low,high=(100,190) if key=='velocity_kmh' else (0,160)
            if not low<=value<=high:
                raise ValueError(f'{key} must be within {low}..{high}')


def mix_quality(pitches):
    """Usage-weighted repertoire rating; zero-used pitches have no effect."""
    if not isinstance(pitches,list) or not pitches:
        raise ValueError('pitch_mix requires a nonempty list')
    pairs=[]
    for pitch in pitches:
        if not isinstance(pitch,dict) or set(pitch)!={'quality','share'}:
            raise ValueError('each pitch requires quality and share')
        quality=number(pitch['quality'],'quality')
        share=number(pitch['share'],'share')
        if not (0<=quality<=160 and 0<=share<=1):
            raise ValueError('pitch quality 0..160 and share 0..1 are required')
        pairs.append((quality,share))
    if abs(sum(s for _,s in pairs)-1)>1e-9:
        raise ValueError('pitch shares must sum to 1')
    return sum(q*s for q,s in pairs)


def project(ability, role, model, overrides=None):
    """Supply exactly three inputs for the existing plate-appearance function."""
    if model=='legacy' and not overrides:
        return ability
    a=initial_profile(ability,role,model)
    if overrides:
        a.update(overrides)
    if model=='legacy':
        axes=BATTING[model] if role=='B' else PITCHING[model]
        core=[a[key] for key in axes]
    elif (role,model)==('B','compact'):
        core=[a['batting_decision'],a['power'],a['batting_decision']]
    elif role=='B':
        core=[a['bat_control']+.30*(a['coverage']-a['bat_control']),a['power'],a['approach']]
    elif model=='compact':
        core=[a['stuff'],a['stuff'],a['command']]
    else:
        speed_signal=50+(a['velocity_kmh']-146)/.35 if overrides and 'velocity_kmh' in overrides else ability['skill'][0]
        movement=mix_quality(a['pitch_mix']) if 'pitch_mix' in a else a['movement']
        core=[a['deception']+.45*(speed_signal-a['deception']),movement,a['command']]
    return dict(ability,skill=core)


def field_input(field_range, aptitude, model):
    if model=='legacy':
        return aptitude
    if model=='blend':
        return (field_range+aptitude)/2
    # Saturation at 70 prevents this multiplier from amplifying raw range.
    realization=.50+.50*max(0.,min(1.,aptitude/70))
    return field_range*realization
