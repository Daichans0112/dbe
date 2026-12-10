"""Run the standard market decade. Use the engine extracted from the specified revision."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import resource
from statistics import mean, median
import sys
from time import perf_counter

from browser_bridge import Bridge, current_players
from contracts import FA_SERVICE, payroll, room

def distribution(values):
    ordered = sorted(values)
    if not ordered:
        return None
    return dict(n=len(ordered), median=median(ordered), mean=round(mean(ordered), 3),
                p90=ordered[(9*len(ordered)-1)//10], p99=ordered[(99*len(ordered)-1)//100], max=ordered[-1])

def run(revision, output):
    started = perf_counter()
    bridge = Bridge()
    seasons = []
    with open(os.devnull, 'w') as sink, redirect_stdout(sink):
        view = bridge.act(dict(op='new', seed=509, role='P'))
        for _ in range(10):
            tick = perf_counter()
            while not view['offseason']:
                for choice in view['choices']:
                    view = bridge.act(dict(op='choose', key=choice['key'], decision='decline'))
                view = bridge.act(dict(op='advance', days=200))
            state = bridge.state
            year = view['year']
            people = {p['id']: p for p in current_players(state)}
            ledger = state['economy']
            market = state['offseason']['market']
            active = ledger['active']
            committed, _ = payroll(ledger, year)
            payroll_by_club = [committed[c,year] for c in range(12)]
            cap_pct = [round(v/row['cap']*100,2) for v,row in zip(payroll_by_club, ledger['clubs'])]
            groups = {key: {} for key in ('age','role','rights','war')}
            appearances = {}
            ranked = []
            war = state['offseason']['market_awards']['war']
            for pid, terms in active.items():
                row = people[int(pid)]
                age = row['ability']['age']
                g = 'under24' if age<24 else '24to29' if age<30 else '30to35' if age<36 else '36plus'
                value = war.get(pid,0)
                games = row['records'].get(f'{year}:first',{}).get('G',0)
                bucket = ('no_first_games' if not games else 'negative' if value<0 else '0to2' if value<2 else '2plus')
                for k,v in zip(groups,(g,row['role'],terms['rights'],bucket)):
                    groups[k].setdefault(v,[]).append(terms['salary'])
                appearances.setdefault(g,[]).append(games)
                if games:
                    ranked.append((value,terms['salary']))
            standings = state['offseason']['result']['standings']
            order = sorted(range(12),key=lambda c:(-standings[c]['W']/max(1,standings[c]['W']+standings[c]['L']),c))
            at = len(state['events'])
            if view['contracts'].get('pending'):
                view=bridge.act(dict(op='market_decision',decision='auto'))
            while view['choices']:
                choice = view['choices'][0]
                view = bridge.act(dict(op='choose',key=choice['key'],decision='decline'))
            view = bridge.act(dict(op='finish'))
            events = bridge.state['events'][at:]
            counts = Counter(e['event'] for e in events if e['event'].startswith('contract_') or e['event'] in ('transfer','release','no_offer_retire','voluntary_retire','rookie'))
            n=len(ranked); sx=sum(x for x,y in ranked); sy=sum(y for x,y in ranked)
            norm=(max(0,n*sum(x*x for x,y in ranked)-sx*sx)*max(0,n*sum(y*y for x,y in ranked)-sy*sy))**.5
            seasons.append(dict(year=year, salaries=distribution([c['salary'] for c in active.values()]),
                groups={a:{k:distribution(v) for k,v in b.items()} for a,b in groups.items()},
                salary_current_war_pearson=round((n*sum(x*y for x,y in ranked)-sx*sy)/norm,4) if norm else None,
                age_first_games={k:distribution(v) for k,v in appearances.items()},
                payroll_pct=cap_pct, payroll_millions=payroll_by_club,
                future_commitments=sum(v for (c,y),v in committed.items() if y>year),
                minimum_future_room=min(room(bridge.state['economy'],year+1).values()),
                offered_terms=dict(Counter(c['end']-c['start']+1 for c in market['terms'].values())),
                renewal_opportunities=sum(r=='reserve' for r in market['rights'].values()),
                fa_service_eligible=sum(market['economy']['service'].get(k,0)>=FA_SERVICE for k in active),
                fa_entrants=sum(r=='fa' for r in market['rights'].values()), multiple_offers=market.get('multiple_candidates'),
                events=dict(counts), standings=order, youth_rookies=counts['rookie'], seconds=round(perf_counter()-tick,3),
                save_bytes=len(bridge.slots['auto'].encode())))
            report=dict(revision=revision, seed=509, clubs=12, calendar=[143,120], seasons=seasons,
                        first_team_win_pct_leaders=dict(Counter(s['standings'][0] for s in seasons)),
                        seconds=round(perf_counter()-started,3), peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            print(year,counts, file=sys.stderr,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run(args.revision,args.output)
