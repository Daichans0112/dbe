"""Same-world comparisons for committed, acquired and trajectory evidence."""
from copy import deepcopy
from unittest import TestCase, main

from browser_bridge import Bridge
from career_rarity import compare_entries


def player(pid, *, role='P', entry='高卒', records=None):
    return dict(id=pid, role=role, club=0, league='first',
                ability=dict(profile={'entry_route':entry}), records=records or {})


def tech(action, year):
    return dict(event=action, day=(year-2027)*365, technology=dict(name='極速フォーク', legendary=True))


class CareerOutcomesRegression(TestCase):
    def setUp(self):
        self.focus = player(1, records={'2031:first':{'G':1,'K':4}, '2032:farm':{'G':3},
                                        '2033:first':{'G':1,'K':4}})
        self.focus['ability'].update(secret_awakenings=[
            dict(kind='exclusive_trait', name='天賦の慧眼', year=2030),
        ], technology_history=[tech('invent', 2031), tech('revive', 2035), tech('learn', 2037)],
            achievements={'k':dict(name='奪三振の実績', year=2036)})
        self.peers=[player(n) for n in range(2,31)]
        self.peers[0]['league']='retired'
        self.peers[0]['ability'].update(secret_awakenings=[
            dict(kind='exclusive_trait', name='天賦の慧眼', year=2031),
            dict(kind='exclusive_trait', name='天賦の慧眼', year=2033),
        ], technology_history=[tech('invent',2030),tech('invent',2034)])
        self.players=[self.focus,*self.peers,player(31,role='B'),player(32,entry='不明'),player(900)]
        self.state=dict(teams=12,games=[143,120],rng_version=3,focus=1,next_year=2037,
                        events=[dict(id=900,event='rookie',year=2035),
                                dict(id=2,event='no_offer_retire',year=2035),
                                dict(id=1,event='rookie',year=2027)],
                        players=self.players)

    def test_archive_and_player_share_acquired_denominator(self):
        b=Bridge()
        b.state=self.state
        before=deepcopy(self.state)
        sample=b.career_comparison()
        self.assertEqual(sample,b.archive()[0]['career_comparison'])
        self.assertEqual((sample['entrants'],sample['horizon']), (30,10))
        found={r['key']:(r['observed'],r['year']) for r in sample['outcomes']}
        self.assertEqual(found,{
            'awakening:天賦の慧眼':(2,2030),
            'legendary:invent:極速フォーク':(2,2031),
            'legendary:revive:極速フォーク':(1,2035),
            'achievement:k':(1,2036),
            'trajectory:first_after_four':(1,2031),
            'trajectory:farm_return':(1,2033),
        })
        self.assertEqual(self.state,before)

    def test_legacy_and_unsupported_keep_display_boundaries(self):
        legacy=compare_entries(self.focus,dict(self.state,rng_version=2),self.players)
        self.assertTrue(legacy['comparisons'])
        self.assertEqual(legacy['outcomes'],[])
        self.assertIsNone(compare_entries(self.focus,dict(self.state,teams=2),self.players))

    def test_retirement_requires_dated_history_and_counts_retirees(self):
        retired=self.peers[0]
        self.assertEqual([row['observed'] for row in compare_entries(retired,self.state,self.players)['outcomes']
                          if row['key']=='trajectory:retired_without_first'],[1])
        state=dict(self.state,events=[])
        self.assertFalse(any(row['kind']=='trajectory'
                             for row in compare_entries(retired,state,self.players)['outcomes']))


if __name__=='__main__':
    main()
