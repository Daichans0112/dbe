"""Choose an actual replacement in the research-only offseason transaction."""
from random import Random
from statistics import mean
from types import SimpleNamespace


def vacancy_selector(fill, seed, pool_size, core, ledger):
    last_id = 0

    def select(store, rng, events, year, club, league, role, world_seed, retirement_policy, **policies):
        nonlocal last_id
        from player_store import Player
        from positioning import aptitude

        start = max(last_id,max(store.players))+1
        last_id = start+pool_size-1
        # Separate candidate qualities and scouting error from other career draws.
        # Draw the slot seed once so subsequent native RNG does not depend on who wins.
        slot_seed = rng.getrandbits(64)
        prospects = []
        for pid in range(start, start+pool_size):
            # The factory allocates max ID + 1. A retired sentinel advances its
            # ID counter without changing roster needs or entering the transaction.
            scratch = SimpleNamespace(players=dict(store.players))
            if pid-1 not in scratch.players:
                scratch.players[pid-1] = Player(pid-1, role, {}, -1, 'retired')
            generated = []
            player = fill(scratch, Random(f'asr-vacancy:{seed}:{slot_seed}:{pid}'), generated,
                          year,club,league,role,world_seed,retirement_policy,**policies)
            assert player.id==pid and len(generated)==1
            a = player.ability
            visible = core(a, role)
            if role=='B':
                objective = .78*mean(visible)+.22*aptitude(a,a['pos'])
            else:
                # Preserve native starter/relief rotation. Estimate general
                # pitching value from observed stuff, command and endurance.
                objective = .85*mean(visible)+.15*a['stamina']
            noise = Random(f'asr-scout:{seed}:{year}:{club}:{pid}').gauss(0,3)
            prospects.append((objective+noise, player, generated[0], objective))
        _, winner, event, _ = max(prospects,key=lambda row:(row[0],-row[1].id))
        assert winner.id not in store.players
        store.players[winner.id] = winner
        events.append(event)
        ledger.append(dict(year=year,club=club,league=league,role=role,winner=winner.id,
            candidates=[dict(id=p.id,scout=score,observed=value) for score,p,_,value in prospects]))
        return winner

    return select
