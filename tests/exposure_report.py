"""Combine matched exposure artifacts and audit actual cross-world draw keys."""
import argparse
from collections import defaultdict
import json
from pathlib import Path


def collisions(keys):
    rows = [{'key': key, 'worlds': sorted(seeds)}
            for key, seeds in sorted(keys.items()) if len(seeds) > 1]
    return dict(count=len(rows), examples=rows[:10])


def audit_reports(reports):
    scenarios = set()
    configurations = set()
    draw_keys = defaultdict(set)
    keys_without_world = defaultdict(set)
    observed = 0
    for report in reports:
        config = report['config']
        configurations.add((config['teams'], tuple(config['games']),
                            config['years'], config.get('retirement_policy')))
        for row in report['careers']:
            if row['focus']:
                scenario = row['seed'], row['role'], row['plan']
                if scenario in scenarios:
                    raise ValueError(f'duplicate focus scenario {scenario}')
                scenarios.add(scenario)
            for season in row.get('annual', []):
                key = season.get('awakening_key')
                if key is None:
                    continue
                observed += 1
                draw_keys[key].add(row['seed'])
                # Use only actual observed eligible draws in this counterfactual.
                if key.startswith(('DBE-awake-v2:', 'DBE-awake-v3:')):
                    legacy = ':'.join(key.rsplit(':', 3)[1:])
                    keys_without_world[legacy].add(row['seed'])
    if len(configurations) != 1:
        raise ValueError('compare runs with the same league configuration and horizon')
    return dict(focus_scenarios=len(scenarios), worlds=len({s[0] for s in scenarios}),
                observed_draws=observed, distinct_keys=len(draw_keys),
                worlds_with_observed_draws=len(set().union(*draw_keys.values())),
                actual_cross_world=collisions(draw_keys),
                without_world_counterfactual=collisions(keys_without_world))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', type=Path, nargs='+')
    parser.add_argument('--assert-isolated', action='store_true')
    args = parser.parse_args()
    report = audit_reports([json.loads(path.read_text(encoding='utf-8')) for path in args.reports])
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.assert_isolated and (report['worlds_with_observed_draws'] < 2
                                 or report['actual_cross_world']['count']):
        raise SystemExit('insufficient eligible data or correlated cross-world keys')


if __name__ == '__main__':
    main()
