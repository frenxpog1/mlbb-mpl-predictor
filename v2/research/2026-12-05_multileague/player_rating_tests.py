"""Tests for player_rating_test.py (2026-12-05). Run: python -I player_rating_tests.py"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import player_rating_test as t  # noqa: E402


class Tests(unittest.TestCase):
    def test_series_probability(self):
        self.assertAlmostEqual(t.series_p(0.5, 3), 0.5)
        self.assertAlmostEqual(t.series_p(0.6, 3), 0.6 ** 2 + 2 * 0.6 ** 2 * 0.4)
        self.assertAlmostEqual(t.series_p(0.6, 5) + t.series_p(0.4, 5), 1.0)

    def test_same_day_results_do_not_leak(self):
        events = t.load()
        class Spy(t.TeamElo):
            def __init__(s): super().__init__(16, 0.75); s.updated_days = set(); s.bad = 0
            def predict(s, e):
                s.bad += e['day'] in s.updated_days
                return super().predict(e)
            def update(s, e):
                s.updated_days.add(e['day']); super().update(e)
        m = Spy(); t.run(events, m)
        self.assertEqual(m.bad, 0)

    def test_offsets_move_only_on_internationals(self):
        events = [e for e in t.load() if e['kind'] == 'domestic'][:500]
        m = t.PlayerElo(12, 64, ph_only=False)
        t.run(events, m)
        self.assertTrue(all(v == 0 for v in m.off.values()))

    def test_reference_matches_project_window(self):
        rows = t.run(t.load(), t.TeamElo(16, 0.75))
        self.assertEqual(t.score(rows, t.TEST)['n'], 384)  # same 384 S12-S17 series as earlier PH research


if __name__ == '__main__':
    unittest.main(verbosity=2)
