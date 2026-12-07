"""Behavioral tests of chronology, data integrity and forecasting contracts."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal
from pipeline import (audit_data, replay, feature_row, mirror, FEATURES, fit_models,
                      probabilities, blend_weights, mixed_strategy, series_win_probability)


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.valid, cls.issues, cls.summary = audit_data()

    def test_future_outcomes_cannot_change_past_features(self):
        valid=self.valid
        cutoff=valid.date.sort_values().iloc[len(valid)//2]
        before,_=replay(valid)
        changed=valid.copy()
        future=changed.date>cutoff
        changed.loc[future,'map_winner']=changed.loc[future].apply(
            lambda r:r.red_side_team if r.map_winner==r.blue_side_team else r.blue_side_team,axis=1)
        after,_=replay(changed)
        mask=before.date<=str(cutoff.date())
        assert_frame_equal(before.loc[mask],after.loc[mask])

    def test_input_row_order_does_not_change_replay(self):
        a,s1=replay(self.valid)
        b,s2=replay(self.valid.sample(frac=1,random_state=7))
        assert_frame_equal(a,b)
        self.assertEqual(s1,s2)

    def test_same_day_other_series_cannot_affect_features(self):
        day=self.valid[self.valid.date==self.valid.date.max()].copy()
        original,_=replay(day)
        mid=day.match_id.iloc[0]
        changed=day.copy()
        mask=changed.match_id==mid
        changed.loc[mask,'map_winner']=changed.loc[mask].apply(
            lambda r:r.red_side_team if r.map_winner==r.blue_side_team else r.blue_side_team,axis=1)
        other,_=replay(changed)
        assert_frame_equal(original[original.match_id!=mid].reset_index(drop=True),
                           other[other.match_id!=mid].reset_index(drop=True))

    def test_live_features_use_known_series_state(self):
        row=feature_row({},'A','B',2,1,0,'A')
        self.assertEqual(row['series_score_diff'],1)
        self.assertEqual(row['previous_result'],1)
        self.assertEqual(row['elo_diff'],0)
        with self.assertRaises(ValueError):feature_row({},'A','B',3,0,0)
        with self.assertRaises(ValueError):feature_row({},'A','B',2,1,0)
        with self.assertRaises(ValueError):feature_row({},'A','B',2,1,0,'B')

    def test_bad_scores_quarantine_whole_series(self):
        root=Path(__file__).resolve().parents[1]/'csv_data'
        m=pd.read_csv(root/'matches.csv');g=pd.read_csv(root/'games.csv')
        mid=self.valid.match_id.iloc[0]
        m.loc[m.match_id==mid,'series_score_a']=99
        with TemporaryDirectory() as temp:
            p=Path(temp);m.to_csv(p/'matches.csv',index=False);g.to_csv(p/'games.csv',index=False)
            accepted,issues,_=audit_data(p)
        self.assertNotIn(mid,set(accepted.match_id))
        self.assertIn('map_count_vs_series_score',issues[issues.match_id==mid].reasons.iloc[0])

    def test_model_symmetry_and_convex_blend(self):
        frame,_=replay(self.valid)
        models=fit_models(frame[frame.season<6])
        sample=frame[FEATURES].tail(20)
        p=probabilities(models,sample)
        q=probabilities(models,mirror(sample))
        np.testing.assert_allclose(p+q,1,atol=1e-12)
        w=blend_weights(p,np.arange(len(p))%2)
        self.assertAlmostEqual(w.sum(),1)
        self.assertTrue((w>=0).all())
        self.assertTrue(((p@w>=0)&(p@w<=1)).all())

    def test_series_probability_and_game_theory(self):
        self.assertAlmostEqual(series_win_probability(.5,3),.5)
        self.assertAlmostEqual(series_win_probability(.6,3),.648)
        self.assertEqual(series_win_probability(.6,3,2,0),1.)
        r=mixed_strategy([[0,-1,1],[1,0,-1],[-1,1,0]])
        np.testing.assert_allclose(r['strategy'],[1/3]*3,atol=1e-7)
        self.assertAlmostEqual(r['value'],0)


if __name__=='__main__':unittest.main(verbosity=2)
