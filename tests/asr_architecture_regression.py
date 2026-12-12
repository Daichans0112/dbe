"""Research contract checks independent of the production simulation workload."""
from math import fsum, isclose
from statistics import mean
import unittest

from asr_architecture import AXES, PRACTICE, allocate, equivalent_core, field_range, generate
from asr_architecture_run import SYSTEMS, Study


class ArchitectureTest(unittest.TestCase):
    def test_generation_preserves_reference_level(self):
        for role in AXES:
            for player in range(50):
                ability = {'id': player, 'skill': [31+player, 60, 52-player*.3]}
                for system in SYSTEMS:
                    study = Study(12, system)
                    self.assertAlmostEqual(mean(study.core(ability, role)), mean(ability['skill']))
                    self.assertEqual(study.core(ability, role), Study(12, system).core(ability, role))
                axes = generate(ability['skill'], role, 12, player)
                self.assertEqual(tuple(axes), AXES[role])
                self.assertNotEqual(axes, generate(ability['skill'], role, 13, player))
                self.assertAlmostEqual(mean(equivalent_core(role, axes)), mean(ability['skill']))

    def test_owner_c_distribution_and_headroom(self):
        for role, menus in PRACTICE.items():
            self.assertEqual(len(menus), 4)
            for menu in menus:
                trial = allocate(role, menu, 3.4)
                stopped = allocate(role, menu, 3.4, dict.fromkeys(AXES[role], 0))
                self.assertTrue(isclose(fsum(trial['primary'].values()), 3.4))
                self.assertTrue(all(v > 0 for v in trial['primary'].values()))
                self.assertTrue(0 < fsum(trial['secondary'].values()) < 3.4)
                self.assertEqual(stopped['secondary'], trial['secondary'])
                self.assertEqual(stopped['unspent_primary'], 3.4)
                self.assertEqual(fsum(stopped['primary'].values()), 0)
            for invalid in (-1, float('nan'), float('inf')):
                with self.assertRaises(ValueError):
                    allocate(role, menu, invalid)

    def test_range_and_fit(self):
        self.assertEqual(field_range(106, 70), 106)
        self.assertEqual(field_range(72, 0), 36)
        self.assertLess(field_range(80, 20), field_range(80, 40))
        self.assertLess(field_range(60, 30), field_range(80, 30))


if __name__ == '__main__':
    unittest.main()
