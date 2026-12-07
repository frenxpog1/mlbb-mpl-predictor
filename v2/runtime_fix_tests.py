import pickle
import tempfile
from unittest.mock import patch
import series_forecast
import unittest
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
from pandas.testing import assert_frame_equal
from series_research import build_features
from series_forecast import record_forecast,query_features,scenario
from patch_features import resolve_patch,eligible_changes
from pipeline import feature_row,series_win_probability


def fixtures():
    return pd.DataFrame([dict(date=f'2026-01-0{i}',season=17,canonical_key=f'm{i}',
        source_fixture_id=f'f{i}',team_a_code='a',team_b_code='b',score_a=2,score_b=0) for i in range(1,4)])


def observations(rows=()):
    return pd.DataFrame(rows,columns=['source_fixture_id','date','team_code','player','game_number'])


class RuntimeFixTests(unittest.TestCase):
    def test_tied_completed_target_and_duplicate_fixture_rejected(self):
        tied=fixtures();tied.loc[0,['score_a','score_b']]=[1,1]
        with self.assertRaisesRegex(ValueError,'binary'):build_features(tied,observations())
        f=fixtures();f.loc[1,'canonical_key']='m1'
        with self.assertRaisesRegex(ValueError,'unique'):build_features(f,observations())

    def test_duplicate_source_fixture_under_another_key_rejected(self):
        f=fixtures();f.loc[1,'source_fixture_id']='f1'
        with self.assertRaisesRegex(ValueError,'Duplicate completed source'):build_features(f,observations())

    def test_missing_model_dependency_fingerprint_blocks_inference(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'local_test_bundle.pkl'
            p.write_bytes(pickle.dumps({'metadata':{'data_snapshot_sha256':'snapshot','code_sha256':{}}}))
            with patch.object(series_forecast,'BUNDLE',p),patch.object(series_forecast,'snapshot_hash',return_value='snapshot'):
                with self.assertRaisesRegex(ValueError,'dependency manifest'):
                    scenario(SimpleNamespace(event_start='2027-01-01T12:00:00+08:00'))

    def test_fractional_negative_nonfinite_and_lexical_scores(self):
        for score in [1.5,-1,float('inf')]:
            f=fixtures().astype({'score_a':object});f.loc[0,'score_a']=score
            with self.assertRaises(ValueError):build_features(f,observations())
        numeric=fixtures();text=numeric.astype({'score_a':str,'score_b':str})
        assert_frame_equal(build_features(numeric,observations()),build_features(text,observations()))

    def test_invalid_date_and_nonboolean_query_flag_rejected(self):
        f=fixtures();f.loc[0,'date']='2026-02-30'
        with self.assertRaises(ValueError):build_features(f,observations())
        f=fixtures();f['prediction_only']='False'
        with self.assertRaisesRegex(ValueError,'boolean'):build_features(f,observations())

    def test_unlinked_wrong_date_and_wrong_team_rosters_cannot_change_history(self):
        f=fixtures();baseline=build_features(f,observations())
        bogus=observations([('unrelated','2026-01-01','a','Fake1',1),
                            ('unrelated','2026-01-02','a','Fake2',1),
                            ('f1','2026-01-02','a','WrongDate',1),
                            ('f2','2026-01-02','other_team','WrongTeam',1)])
        assert_frame_equal(baseline,build_features(f,bogus))

    def test_valid_linked_rosters_still_enter_later_day_history(self):
        obs=observations([('f1','2026-01-01','a','Real1',1),('f2','2026-01-02','a','Real2',1)])
        frame=build_features(fixtures(),obs)
        self.assertEqual(frame.iloc[0].past_roster_coverage_diff,0)
        self.assertEqual(frame.iloc[2].past_roster_coverage_diff,1)

    def test_patch_assignment_rejects_unknown_timezone_and_bad_source(self):
        row=dict(source_fixture_id='X',patch_version='2.1.67',verification='tournament_patch_confirmed',
                 source_url='https://example.test/patch',known_at='2026-01-01T08:00:00+08:00')
        df=pd.DataFrame([row]);cutoff='2026-01-01T00:01:00Z'
        self.assertEqual(resolve_patch('X',df,cutoff),'2.1.67')
        for key,value in [('known_at','2026-01-01T00:00:00'),('known_at','bad'),('source_url','https://')]:
            bad=pd.DataFrame([{**row,key:value}]);self.assertIsNone(resolve_patch('X',bad,cutoff))
        self.assertIsNone(resolve_patch('X',df,'2026-01-02'))

    def test_patch_changes_fail_closed_on_missing_source_and_ambiguous_time(self):
        row=dict(patch_version='P',mode='tournament_5v5',verification='verified_change',
                 known_at='2026-01-01T00:00:00Z',source_url='https://example.test/patch')
        changes=pd.DataFrame([row,{**row,'known_at':'2026-01-01T00:00:00'},
                              {**row,'source_url':'https://'},{**row,'known_at':'2027-01-01T00:00:00Z'}])
        self.assertEqual(len(eligible_changes(changes,'P','2026-01-02T00:00:00Z')),1)
        self.assertTrue(eligible_changes(changes.drop(columns='source_url'),'P','2026-01-02T00:00:00Z').empty)
        self.assertTrue(eligible_changes(changes,'P','2026-01-02').empty)

    def test_forecasts_reject_same_team_naive_time_and_incomplete_url_without_writing(self):
        future=(pd.Timestamp.now(tz='UTC')+pd.Timedelta(days=3)).isoformat()
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'forecasts.csv'
            for event,a,b,url in [(future,'a','a','https://example.test'),
                                  ('2027-01-01','a','b','https://example.test'),
                                  (future,'a','b','https://')]:
                with self.assertRaises(ValueError):record_forecast(event,a,b,.6,'a'*64,'b'*64,url,p)
                self.assertFalse(p.exists())

    def test_scenario_invalid_time_is_rejected_before_inference(self):
        with self.assertRaises(ValueError):scenario(SimpleNamespace(event_start='2027-01-01'))
        with self.assertRaises(ValueError):query_features(fixtures(),observations(),'a','b','NaT')

    def test_cutoff_uses_philippine_calendar_not_input_offset(self):
        f=fixtures();obs=observations()
        # Jan 3 at 20:00 UTC is Jan 4 in the Philippines: after the Jan 3 history.
        self.assertEqual(len(query_features(f,obs,'a','b','2026-01-03T20:00:00Z')),1)
        # Jan 4 at +14 is still Jan 3 in the Philippines: history would leak.
        with self.assertRaises(ValueError):query_features(f,obs,'a','b','2026-01-04T00:30:00+14:00')

    def test_fractional_map_state_and_probability_scores_rejected(self):
        for args in [(1.5,.5,0,None),(2,1.5,-.5,'a')]:
            with self.assertRaises(ValueError):feature_row({},'a','b',*args)
        with self.assertRaises(ValueError):series_win_probability(.6,3,.5,0)
        self.assertAlmostEqual(series_win_probability(.6,3),.648)


if __name__=='__main__':unittest.main(verbosity=2)
