"""Exercise two normal-potential draft picks in standard 12-club browser-engine careers."""
import argparse
import contextlib
import io
import json
from pathlib import Path

from browser_bridge import Bridge


def audit(role, output, years, resume=None):
    seed, candidate, focus_plan = {'B': (42, 391, 'contact'), 'P': (509, 508, 'control')}[role]
    bridge = Bridge()

    def act(**action):
        with contextlib.redirect_stdout(io.StringIO()):
            return bridge.act(action)

    if resume:
        view = bridge.restore(json.loads(resume.read_text())['slots'])
        assert bridge.state['seed'] == seed and view['player']['id'] == candidate
    else:
        view = act(op='new', seed=seed, role=role, candidate=candidate)
    assert view['player']['ability']['traits']['potential'] == 'normal'
    assert bridge.state['teams'] == 12 and tuple(bridge.state['games']) == (143, 120)
    print(json.dumps({'role': role, 'seed': seed, 'pick': candidate, 'initial': view['player']['ability']['skill']}), flush=True)
    while len(bridge.state['history']) < years and view['player']['league'] != 'retired':
        year = view['year']
        start_league = view['player']['league']
        plan = focus_plan if (year - 2027) % 2 == 0 else 'analysis'
        act(op='season_training', plan=plan)
        view = act(op='advance', days=7)
        while not view['offseason']:
            for choice in view['choices']:
                view = act(op='choose', key=choice['key'], decision='decline')
            view = act(op='advance', days=200)
        end = view
        focus = bridge.state['focus']
        roster_events = bridge.state['offseason']['result']['events']
        roster_moves = [{'day': item['day'], 'to': 'first' if item.get('up') == focus else 'farm'}
                        for item in roster_events if focus in (item.get('up'), item.get('down'))]
        expected_moves = [(item['day'] + 1, item['to']) for item in roster_moves]
        assert [(item['day'], item['league']) for item in view['roster_moves']] == expected_moves
        for choice in view['choices']:
            view = act(op='choose', key=choice['key'], decision='decline')
        view = act(op='finish')
        saved = Bridge().restore(bridge.slots)
        actual = [(e['day'], e['league']) for e in saved['events']
                  if e.get('event') == 'roster_move' and e['year'] == year]
        assert actual == expected_moves and saved['roster_moves'] == []
        print(json.dumps(dict(year=year, start=start_league, next=view['player']['league'],
                              games={k: row.get('G', 0) for k, row in end['player']['records'].items()
                                     if k.startswith(f'{year}:')},
                              practice={k: row['sessions'] for k, row in end['career_info']['growth']['practice'].items()},
                              moves=roster_moves,
                              outcomes=[event['event'] for event in view['events'] if event.get('year') == year])),
              flush=True)
        output.write_text(json.dumps({'format': 'DBE-slots-1', 'slots': bridge.slots}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=('B', 'P'))
    parser.add_argument('output', type=Path)
    parser.add_argument('--years', type=int, default=6)
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    audit(args.role, args.output, args.years, args.resume)
