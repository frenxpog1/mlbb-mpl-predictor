"""Tests for the new source recovery, patch gates and pre-series feature timeline."""
import unittest
import json
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal
from recover_data import EVIDENCE,CURATED,fnv,decode_observations,read_schedule
from patch_features import resolve_patch,eligible_changes,exposure
from series_research import build_features
from reconcile_archive import verify_blobs
from series_forecast import query_features,record_forecast,record_outcome,append_record,FIELDS


class ResearchTests(unittest.TestCase):
    def test_source_transfer_and_counts(self):
        appendix=json.loads((EVIDENCE/'s18_dictionary_append.json').read_text())
        self.assertEqual(fnv(json.dumps(appendix,separators=(',',':'),ensure_ascii=False)),'db18089')
        self.assertEqual(fnv((EVIDENCE/'s17_scoreboards.txt').read_text().strip()),'d7ec8239')
        self.assertEqual(fnv((EVIDENCE/'s18_scoreboards.txt').read_text().strip()),'3d63b977')
        obs,maps=decode_observations()
        self.assertEqual(len(maps),341);self.assertEqual(len(obs),3410)
        self.assertEqual(obs.hero.eq('').sum(),2)
        self.assertTrue(maps.winner.eq('').all())
        self.assertTrue(obs.groupby(['season','source_fixture_id','game_number','team_code']).size().eq(5).all())

    def test_schedule_scores_and_times(self):
        for season in [17,18]:
            x=read_schedule(season)
            self.assertEqual(len(x),64)
            self.assertFalse(x.canonical_key.duplicated().any())
            self.assertTrue(x.scheduled_start.str.endswith('+08:00').all())
        self.assertEqual(read_schedule(18).date.max(),'2026-10-25')

    def test_conflicts_retained_and_not_silently_replaced(self):
        checks=pd.read_csv(CURATED/'draft_reconciliation.csv')
        self.assertEqual(checks.issue.value_counts()['substantive_source_conflict'],2)
        self.assertEqual(checks.issue.value_counts()['name_alias_candidate'],10)
        verification=pd.read_csv(CURATED/'fixture_reconciliation.csv')
        self.assertFalse(verification[verification.season==6].match.iloc[0])

    def test_patch_assignment_needs_exact_tournament_evidence(self):
        x=pd.DataFrame([dict(source_fixture_id='X',patch_version='2.1.61 – 2.1.67a',
                             verification='tournament_patch_confirmed',source_url='https://example.org')])
        self.assertIsNone(resolve_patch('X',x))
        x.loc[0,'patch_version']='2.1.67a';x.loc[0,'verification']='release_date_assumption'
        self.assertIsNone(resolve_patch('X',x))
        x.loc[0,'verification']='tournament_patch_confirmed'
        self.assertEqual(resolve_patch('X',x),'2.1.67a')
        self.assertIsNone(resolve_patch('X',x,'2026-02-01T00:00:00Z'))
        x['known_at']='2026-03-01T00:00:00Z'
        self.assertIsNone(resolve_patch('X',x,'2026-02-01T00:00:00Z'))

    def test_brawl_and_future_notes_are_not_competitive_features(self):
        base=dict(patch_version='P',entity_type='hero',entity_key='h',attribute='cooldown',
                  old_value=10,new_value=8,unit='seconds',mode='tournament_5v5',
                  verification='verified_change',known_at='2026-01-01T00:00:00Z',source_url='https://example.org/patch')
        changes=pd.DataFrame([base,{**base,'mode':'brawl'},{**base,'known_at':'2027-01-01T00:00:00Z'}])
        admitted=eligible_changes(changes,'P','2026-02-01T00:00:00+08:00')
        self.assertEqual(len(admitted),1)
        self.assertAlmostEqual(exposure({'h':.5},admitted)['hero_cooldown_seconds'],-.1)
        self.assertTrue(eligible_changes(changes,None,'2026-02-01T00:00:00+08:00').empty)

    def test_future_rosters_and_results_cannot_change_past(self):
        fixtures=pd.read_csv(CURATED/'verified_series.csv');obs=pd.read_csv(CURATED/'player_hero_observations.csv',keep_default_na=False)
        a=build_features(fixtures,obs)
        changed=fixtures.copy();future=changed.date>'2026-05-17'
        changed.loc[future,['score_a','score_b']]=changed.loc[future,['score_b','score_a']].to_numpy()
        altered=obs.copy();altered.loc[altered.date>'2026-05-17','player']='future_unknown'
        b=build_features(changed,altered)
        assert_frame_equal(a[a.date<='2026-05-17'],b[b.date<='2026-05-17'])

    def test_all_supplemented_winners_reconcile(self):
        verify_blobs()
        self.assertEqual(fnv((EVIDENCE/'s17_advisor_sequences.txt').read_text().strip()),'d8be3065')
        maps=pd.read_csv(CURATED/'map_results.csv')
        fixtures=pd.read_csv(CURATED/'verified_series.csv').set_index('source_fixture_id')
        self.assertEqual(len(maps),341)
        self.assertFalse(maps.winner.isna().any())
        self.assertFalse(maps.duplicated(['season','source_fixture_id','game_number']).any())
        for fixture,g in maps.groupby('source_fixture_id'):
            f=fixtures.loc[fixture]
            self.assertEqual(g.winner.eq(f.team_a_code).sum(),f.score_a)
            self.assertEqual(g.winner.eq(f.team_b_code).sum(),f.score_b)

    def test_season6_resolutions_preserve_archive_disagreement(self):
        self.assertEqual(fnv((EVIDENCE/'s6_schedule_scores.txt').read_text().strip()),'6954b9d5')
        extended=pd.read_csv(CURATED/'verified_series_extended.csv')
        self.assertEqual(len(extended),852)
        self.assertFalse(extended.canonical_key.duplicated().any())
        fixes=pd.read_csv(CURATED/'s6_source_conflicts.csv')
        self.assertEqual(len(fixes),6)
        aura=extended[extended.source_fixture_id=='aura-onic-20201023'].iloc[0]
        self.assertEqual((aura.score_a,aura.score_b),(0,3))

    def test_queries_have_no_outcome_and_reverse_consistently(self):
        fixtures=pd.read_csv(CURATED/'verified_series.csv');obs=pd.read_csv(CURATED/'player_hero_observations.csv',keep_default_na=False)
        before=fixtures.copy(deep=True)
        a=query_features(fixtures,obs,'tlph','rora','2027-01-01')
        b=query_features(fixtures,obs,'rora','tlph','2027-01-01')
        self.assertAlmostEqual(a.elo_diff.iloc[0],-b.elo_diff.iloc[0])
        assert_frame_equal(fixtures,before)
        with self.assertRaises(ValueError):query_features(fixtures,obs,'tlph','rora','2026-10-25')

    def test_real_time_ledger_rejects_backdating_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            forecasts=Path(temp)/'forecasts.csv';outcomes=Path(temp)/'outcomes.csv'
            with self.assertRaises(ValueError):record_forecast('2020-01-01T00:00:00Z','a','b',.6,'a'*64,'b'*64,'https://example.org',forecasts)
            future=(pd.Timestamp.now(tz='UTC')+pd.Timedelta(days=3)).isoformat()
            row=record_forecast(future,'a','b',.6,'a'*64,'b'*64,'https://example.org',forecasts)
            original=forecasts.read_bytes()
            with self.assertRaises(ValueError):append_record(forecasts,FIELDS,row)
            self.assertEqual(original,forecasts.read_bytes())
            with self.assertRaises(ValueError):record_outcome(row['forecast_id'],1,'https://example.org',forecasts,outcomes)
            # A synthetic historical ledger is confined to this temporary test directory.
            historical=dict(row,forecast_id='synthetic_past',event_start_utc='2020-01-01T00:00:00Z')
            append_record(forecasts,FIELDS,historical)
            original=forecasts.read_bytes();record_outcome('synthetic_past',1,'https://example.org',forecasts,outcomes)
            self.assertEqual(original,forecasts.read_bytes())


if __name__=='__main__':unittest.main(verbosity=2)
