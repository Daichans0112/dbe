"""Observe natural careers and the production legendary gates without modifying draws."""
import argparse
import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from functools import partial
from pathlib import Path
from unittest.mock import patch

from browser_bridge import Bridge, current_players
from career_turning_points import TRIAL, ENCOUNTER
from simulation_lab import advance_season
import technology
import career_turning_points as turning
from health import available, fatigue_score


def audit(seed, seasons, policy=1):
    bridge = Bridge()
    decisions = []
    gates = Counter()
    candidates = Counter()
    eligibility = technology.eligible_legendary

    def observe(player):
        options = eligibility(player)
        ability = player.ability
        latent = ability['latent']
        owned = ability.get('technologies', [])
        gates['research_checks'] += 1
        gates['innovation_below_75'] += latent['innovation'] < 75
        gates['adaptation_below_60'] += latent['adaptation'] < 60
        gates['both_latent_requirements'] += latent['innovation'] >= 75 and latent['adaptation'] >= 60
        gates['any_rating_requirements'] += any(
            all(technology.rating(ability,key) >= cutoff for key,cutoff in req)
            for _,_,req in technology.LEGENDARY[player.role])
        gates['latent_and_ratings'] += bool(options)
        if options:
            gates['existing_legendary'] += any(t.get('legendary') for t in owned)
            gates['at_least_one_eligible_axis_has_room'] += len(owned)<3 or any(
                t['skill']==axis for axis,_,_ in options for t in owned)
        return options

    def measure(ordinary, player, peers, world, year, day, games, **kw):
        result=turning.opportunities(ordinary,player,peers,world,year,day,games,**kw)
        absolute=(year-2027)*365+day
        if (ordinary['kind'] not in turning.PRIORITY and games[0]-day>=14
                and available(player,absolute) and fatigue_score(player.role,player.fatigue)<65):
            candidates[(player.role,player.league)]+=1
        return result

    def action(cmd):
        offer = bridge.state.get('season_offer')
        if cmd['op']=='choose' and offer and offer['kind'] in (TRIAL,ENCOUNTER,turning.REBUILD):
            cmd = dict(cmd,decision='accept')
            decisions.append(offer['kind'])
        bridge.step(cmd)

    with (open(os.devnull,'w') as sink, redirect_stdout(sink),
          patch('technology.eligible_legendary',observe), patch('integrated.opportunities',measure),
          patch('browser_bridge.opportunities',measure)):
        bridge.step(dict(op='new',seed=seed,role='P' if seed%2==0 else 'B'))
        bridge.state['career_turning_points']=policy
        for _ in range(seasons):
            advance_season(bridge,action)
    players = {p['id']:p for p in current_players(bridge.state)}
    offers = Counter((row['kind'],row['accepted']) for p in players.values()
                     for row in p['ability'].get('season_event_log',[])
                     if row['kind'] in (TRIAL,ENCOUNTER,turning.REBUILD))
    endings = [e for e in bridge.state['events'] if e['event'] in
               ('first_team_trial_end','first_team_mentor_end','first_team_debut_insight')]
    for event in endings:
        p = players[event['id']]
        event['player_name'] = p['ability']['profile']['name']
        event['role']=p['role']
        event['final_league']=p['league']
        farm=p['records'].get(f"{event['year']}:farm",{})
        event['season_farm_games']=farm.get('G',0)
        if p['role']=='P':event['season_farm_starts']=farm.get('GS',0)
        event['season_first_games'] = p['records'].get(f"{event['year']}:first",{}).get('G',0)
    focus = players[bridge.state['focus']]
    return dict(seed=seed, years=[row['year'] for row in bridge.state['history']],
                offers=[(*key,n) for key,n in sorted(offers.items())], completions=endings,
                policy=policy, sampled_healthy_offer_slots=[(*key,n) for key,n in sorted(candidates.items())],
                legendary=dict(gates, inventions=sum(
                    row['event']=='invent' and bool(row['technology'].get('legendary'))
                    for p in players.values() for row in p['ability'].get('technology_history',[]))),
                focus=dict(id=focus['id'],role=focus['role'],name=focus['ability']['profile']['name'],
                           choices=decisions,games={k:row['G'] for k,row in focus['records'].items()},
                           league=focus['league']))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', nargs='+', type=int, default=[509,510,511])
    parser.add_argument('--seasons', type=int, default=4)
    parser.add_argument('--policy',type=int,choices=(1,2),default=1)
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or min(args.workers,args.seasons) < 1:
        parser.error('unique seeds and positive worker and season counts required')
    with ProcessPoolExecutor(min(args.workers,len(args.seeds))) as pool:
        results = list(pool.map(partial(audit,seasons=args.seasons,policy=args.policy),args.seeds))
    args.output.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
