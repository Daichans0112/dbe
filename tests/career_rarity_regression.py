"""Museum comparison: fixed periods, documented entrants and preserved evidence."""
from copy import deepcopy
from unittest import TestCase

from browser_bridge import Bridge
from career_rarity import compare_entries
from career_exposure_audit import summary


def make_player(pid, role='B', routes='高卒', records=None, league='first'):
    return dict(id=pid, role=role, league=league, club=0,
                ability=dict(profile=dict(name=f'Player {pid}', entry_route=routes)),
                records=records or {})


class RarityRegression(TestCase):
    def setUp(self):
        self.focus = make_player(313, records={
            '2027:first': {'1B': 21, 'HR': 2},
            '2028:first': {'1B': 9, 'HR': 1},
            '2029:farm': {'1B': 200},
            '2038:first': {'1B': 80},
        }, league='retired')
        self.players = [self.focus, make_player(4, routes='不明'),
                        make_player(14, 'P'), make_player(999, records={'2030:first': {'1B': 300}})]
        self.events = [dict(id=313, event='rookie', year=2027, day=1),
                       dict(id=313, event='no_offer_retire', year=2039),
                       dict(id=999, event='rookie', year=2035)]
        for i in range(30):
            pid = 700 + i
            records = {'2028:first': {'1B': 33 if i==0 else 10}}
            self.players.append(make_player(pid, records=records, league='retired' if i else 'first'))
            self.events.append(dict(id=pid,event='rookie',year=2027))
        self.state = dict(teams=12, games=[143,120], next_year=2038, events=self.events,
                          focus=313, players=self.players)

    def test_descriptive_census(self):
        actual = compare_entries(self.focus, self.state, self.players)
        self.assertEqual(actual['horizon'], 10)
        self.assertEqual(actual['entrants'], 31)
        hits = next(row for row in actual['comparisons'] if row['key']=='hits2000')
        self.assertEqual((hits['value'],hits['observed']), (33,2))
        self.assertEqual(actual['method'], 'same-world-entrant-window-v1')
        # A later year is visible to the 20-season comparison only.
        later = compare_entries(self.focus, dict(self.state,next_year=2048), self.players)
        self.assertEqual(later['horizon'],20)
        self.assertEqual(next(row['value'] for row in later['comparisons'] if row['key']=='hits2000'),113)

    def test_config_censoring_and_minimum(self):
        self.assertIsNone(compare_entries(self.focus, dict(self.state,teams=2), self.players))
        self.assertIsNone(compare_entries(self.focus, dict(self.state,games=[40,36]), self.players))
        self.assertIsNone(compare_entries(self.focus, dict(self.state,next_year=2037), self.players))
        self.assertIsNone(compare_entries(self.focus, self.state, self.players[:-2]))
        self.assertIsNone(compare_entries(self.players[1], self.state, self.players))

    def test_museum_preserves_commit_evidence(self):
        bridge = Bridge()
        bridge.state = self.state
        snapshot = deepcopy(bridge.state)
        entry, = bridge.archive()
        self.assertEqual([m['event']['event'] for m in entry['moments']], ['rookie','no_offer_retire'])
        self.assertEqual(entry['career_comparison']['entrants'],31)
        self.assertEqual(bridge.state,snapshot)

    def test_audit_subtype_rate_denominators(self):
        base = dict(plan='balanced',role='B',entry_potential='normal',annual=[])
        rows = [dict(base, exit_year=4, outcomes={'awakening:skill_breakthrough':3}),
                dict(base, exit_year=7,outcomes={}),
                dict(base, exit_year=None,outcomes={'legendary:learn:name':8})]
        overall = summary(rows,20)
        if 'entrants:all' in overall:
            self.assertEqual(overall['entrants:all']['players'],3)
        at5 = overall['balanced:all']['checkpoints'][5]
        at10 = summary(rows,20)['balanced:all']['checkpoints'][10]
        self.assertEqual(at5['observed'],1)
        self.assertEqual(at5['subtype_rates']['awakening:skill_breakthrough']['entrants_observed'],1)
        self.assertEqual(at5['subtype_rates']['awakening:potential_breakthrough']['entrant_fraction'],0)
        self.assertEqual(at5['fraction_among_still_active'],0)
        self.assertEqual(at10['retired_without_outcome'],1)
        self.assertEqual(at10['active_after_offseason'],1)
        self.assertEqual(at10['fraction_among_still_active'],1)
        subtype=at10['subtype_rates']['legendary:learn:name']
        self.assertEqual((subtype['entrants_observed'],subtype['entrants_total']), (1,3))
        self.assertEqual((subtype['active_observed'],subtype['active_total']), (1,1))
        absent=summary([rows[0]],20)['balanced:all']['checkpoints'][5]
        self.assertIsNone(absent['fraction_among_still_active'])
        self.assertIsNone(absent['subtype_rates']['awakening:skill_breakthrough']['active_fraction'])


if __name__=='__main__':
    from unittest import main
    main()
