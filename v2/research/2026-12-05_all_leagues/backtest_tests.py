"""Tests for backtest.py (2026-12-05). Run: python -I backtest_tests.py"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest as b  # noqa: E402

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.ev = b.load()
    def test_no_same_day_leak(self):
        class Spy(b.Engine):
            days = set(); bad = 0
            def predict(s, e):
                Spy.bad += e['day'] in Spy.days; return super().predict(e)
            def update(s, e):
                Spy.days.add(e['day']); super().update(e)
        b.run(self.ev, Spy(scope='pooled', k_off=16), lambda e: True)
        self.assertEqual(Spy.bad, 0)
    def test_offsets_only_move_on_internationals(self):
        eng = b.Engine(scope='pooled', k_off=64)
        for e in self.ev:
            if e['kind'] == 'domestic': eng.update(e)
        self.assertTrue(all(v == 0 for v in eng.off.values()))
    def test_league_scope_ignores_other_leagues(self):
        eng = b.Engine(scope='league', league='MPL PH')
        for e in self.ev:
            if e['league'] != 'MPL PH': eng.update(e)
        self.assertEqual(eng.base, {})
    def test_ceiling_is_a_probability_above_half(self):
        c = b.ceiling(self.ev, 'MPL PH', sims=20)
        self.assertTrue(0.5 < c['bo3_ceiling'] < 1)

if __name__ == '__main__':
    unittest.main(verbosity=2)
