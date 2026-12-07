import unittest
from pathlib import Path
import pandas as pd
from pandas.testing import assert_frame_equal
from outcome_semantics import administrative_results, competitive_fixtures
from merged_training import populations, build, extra_features, CUR
from merged_training_round2 import round2_features
from series_research import build_features


class AdministrativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = populations()['frozen_s7_s18']
        cls.obs = pd.read_csv(CUR / 'player_hero_observations.csv', keep_default_na=False)
        cls.fid = administrative_results()[0]['source_fixture_id']

    def test_known_award_removed_and_standings_input_preserved(self):
        original = self.fx.copy(deep=True)
        clean = competitive_fixtures(self.fx)
        self.assertEqual(len(clean), 778)
        self.assertNotIn(self.fid, set(clean.source_fixture_id))
        assert_frame_equal(self.fx, original)

    def test_all_history_builders_equal_physically_deleting_award(self):
        clean = self.fx[self.fx.source_fixture_id != self.fid]
        for fn in [build_features, extra_features, build]:
            assert_frame_equal(fn(self.fx, self.obs), fn(clean, self.obs))
        assert_frame_equal(round2_features(self.fx), round2_features(clean))

    def test_archived_reproduction_remains_explicit(self):
        self.assertEqual(len(build(self.fx, self.obs, outcome_policy='legacy_reproduction')), 779)
        with self.assertRaises(ValueError): competitive_fixtures(self.fx, 'silent_guess')

    def test_changed_id_cannot_hide_same_no_play_event(self):
        changed = self.fx.copy()
        changed.loc[changed.source_fixture_id == self.fid, 'source_fixture_id'] = 'alias-id'
        self.assertEqual(len(competitive_fixtures(changed)), 778)

    def test_conflicting_award_cannot_be_silently_excluded(self):
        for field, value in [('date', '2022-03-14'), ('score_b', 1), ('team_b_code', 'unrelated')]:
            changed = self.fx.copy()
            changed.loc[changed.source_fixture_id == self.fid, field] = value
            with self.assertRaises(ValueError): competitive_fixtures(changed)

    def test_duplicate_dataframe_indices_do_not_delete_unrelated_events(self):
        two = self.fx[self.fx.source_fixture_id == self.fid].copy()
        two = pd.concat([two, self.fx.iloc[[0]]]); two.index = [0, 0]
        self.assertEqual(competitive_fixtures(two).source_fixture_id.tolist(), self.fx.iloc[[0]].source_fixture_id.tolist())

    def test_reversed_orientation_still_excludes_award(self):
        changed = self.fx.copy()
        mask = changed.source_fixture_id == self.fid
        changed.loc[mask, ['team_a_code', 'team_b_code']] = changed.loc[mask, ['team_b_code', 'team_a_code']].to_numpy()
        changed.loc[mask, ['score_a', 'score_b']] = changed.loc[mask, ['score_b', 'score_a']].to_numpy()
        self.assertEqual(len(competitive_fixtures(changed)), 778)

    def test_legacy_raw_map_pipeline_excludes_placeholder_games(self):
        from pipeline import audit_data
        maps, issues, _ = audit_data()
        self.assertNotIn(self.fid, set(maps.match_id))
        issue = issues[issues.match_id == self.fid].iloc[0]
        self.assertIn('administrative_award_no_play', issue.reasons)

    def test_policy_is_part_of_saved_forecast_fingerprints(self):
        import series_forecast
        self.assertIn('outcome_semantics.py', series_forecast.MODEL_CODE_FILES)
        from unittest.mock import patch
        original = series_forecast.sha
        base = series_forecast.snapshot_hash()
        with patch.object(series_forecast,'sha',side_effect=lambda p:'changed' if Path(p).name=='administrative_series_results.csv' else original(p)):
            self.assertNotEqual(series_forecast.snapshot_hash(),base)

    def test_admission_records_exclusion_without_new_training_label(self):
        import csv
        from data_admission import BASE, ADMIN_RESULTS, LAYERS, V, audit
        data={p:[] for p in LAYERS}
        for p in [BASE,ADMIN_RESULTS]:
            with (V/p).open() as f:data[p]=list(csv.DictReader(f))
        result=audit(data)[-1]
        self.assertEqual(result['decision'],'exclusion_policy_only')
        self.assertFalse(result['new_training_admitted'])
        data[ADMIN_RESULTS][0]['actual_maps_played']='1'
        self.assertEqual(audit(data)[-1]['decision'],'quarantined')


if __name__ == '__main__': unittest.main()
