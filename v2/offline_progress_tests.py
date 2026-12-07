"""Behavioral tests for the Dec 4 candidate bundle and missing-map reconciliation.
Run from the repository root: python3 v2/offline_progress_tests.py"""
import hashlib
import unittest
import numpy as np
import pandas as pd

import candidate_bundle as cb
import missing_map_reconciliation as mm

SHA = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


class CandidateBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx, cls.obs = cb.load()
        cls.frame = cb.feature_frame(cls.fx, cls.obs)

    def test_end_state_reproduces_next_day_features(self):
        days = sorted(self.frame.date.unique())
        for d in [days[40], days[200], days[-1]]:
            state = cb.end_state(self.fx[self.fx.date < d])
            for r in self.frame[self.frame.date == d].itertuples():
                q = cb.query_features(state, r.a, r.b).iloc[0]
                self.assertAlmostEqual(q.map_elo_diff, r.map_elo_diff, places=9)
                self.assertAlmostEqual(q.residual_diff, r.residual_diff, places=12)

    def test_training_refuses_overwrite(self):
        with self.assertRaises(FileExistsError):
            cb.train()

    def test_scenario_never_touches_ledger(self):
        led = [cb.V / 'data/prospective_forecasts.csv', cb.V / 'data/prospective_outcomes.csv']
        before = [SHA(p) for p in led]
        bundle = cb.load_bundle()
        x = cb.query_features(bundle['metadata']['end_state'], 'tlph', 'rora')
        p = bundle['model'].predict_proba(x)[0, 1]
        self.assertTrue(0 < p < 1)
        self.assertEqual(before, [SHA(p) for p in led])

    def test_bundle_is_separate_from_reference(self):
        import series_forecast as sf
        self.assertNotEqual(sf.MODEL_VERSION, cb.MODEL_VERSION)
        self.assertNotEqual(sf.BUNDLE, cb.BUNDLE)


class MissingMapTests(unittest.TestCase):
    def test_reconciliation_is_read_only_and_consistent(self):
        files = [mm.CUR / n for n in ['s1_s3_score_derived_map_winners.csv', 's2_regular_season_map_observations.csv',
                                     's2_primary_playoff_map_results.csv']]
        before = [SHA(p) for p in files]
        m, unlinked = mm.reconcile()
        self.assertEqual(before, [SHA(p) for p in files])
        self.assertEqual(len(m), 339)
        self.assertFalse(m.duplicated(['match_id', 'game_number']).any())
        self.assertEqual((m.reconciliation == 'observed_conflicts_with_forced').sum(), 0)
        self.assertEqual((m.reconciliation == 'observed_label_not_a_participant').sum(), 0)
        self.assertTrue((m.training_admitted == False).all())

    def test_one_observed_game_completes_order_without_claiming_observation(self):
        m, _ = mm.reconcile()
        g = m[m.match_id == '65857a2e-4543-4771-8221-8d9230fef7bf'].set_index('game_number')
        self.assertEqual(g.loc[1, 'observed_norm'], 'Finesse Solid')
        self.assertTrue(pd.isna(g.loc[2, 'observed_winner']))
        self.assertEqual(g.loc[2, 'inferred_map_winner'], 'Aether Main')
        self.assertEqual(g.loc[2, 'reconciliation'], 'order_completed_from_one_observed_game_and_score')

    def test_events_missing_from_legacy_are_not_merged(self):
        _, unlinked = mm.reconcile()
        self.assertEqual(sorted(unlinked.fixture_id.unique()), ['mplph:s2:2019-01-13:grand_final'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
