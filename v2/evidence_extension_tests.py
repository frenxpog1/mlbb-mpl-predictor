import unittest
from bracket_completeness import compare_claim
from continue_research import ROOT, V2, read
from forecast_context import admit_map_context, map_scenario_summary


class ExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matches = read(ROOT/'csv_data/matches.csv')
        cls.claims = read(V2/'data/evidence/early_playoff_round_claims.csv')

    def test_all_nine_existing_s2_scores_corroborated_and_final_not_merged(self):
        result = [compare_claim(c, self.matches) for c in self.claims if c['season']=='2']
        self.assertEqual(sum(bool(r['score_agreement_ids']) for r in result), 9)
        final = next(r for r in result if r['source_round']=='grand_final')
        upper = next(r for r in result if r['source_round']=='upper_final')
        self.assertEqual(final['legacy_candidate_ids'], upper['legacy_candidate_ids'])
        self.assertEqual(final['score_agreement_ids'], '')
        self.assertFalse(final['training_admitted'])
        self.assertEqual(final['status'], 'no_score_representation_same_pair_date')

    def test_s4_incomplete_final_does_not_overwrite_three_map_record(self):
        result = compare_claim(self.claims[-1], self.matches)
        self.assertEqual(result['legacy_candidate_count'], 1)
        self.assertEqual(result['score_agreement_ids'], '')
        self.assertFalse(result['round_verified_in_legacy'])

    def test_same_day_two_series_can_coexist_without_pair_deduplication(self):
        final = next(c for c in self.claims if c['season']=='2' and c['source_round']=='grand_final')
        synthetic = dict(next(m for m in self.matches if m['match_id']=='3f392f3f-eefa-494e-a45c-77cee326710d'),
                         match_id='synthetic-final',series_score_a='1',series_score_b='3')
        result = compare_claim(final, self.matches+[synthetic])
        self.assertEqual(result['legacy_candidate_count'], 2)
        self.assertEqual(result['score_agreement_ids'], 'synthetic-final')

    def test_actual_map_is_not_allowed_before_draft_or_from_announcement(self):
        obs=dict(grade='primary_fixture_observation',fixture_id='X',game_number=1,
                 variant='dangerous_grass',source_url='https://example.test/vod',known_at_utc='2026-01-01T10:00:00Z')
        args=dict(fixture_id='X',game_number=1,forecast_stage='after_map_reveal',cutoff='2026-01-01T10:01:00Z')
        self.assertTrue(admit_map_context(obs,**args)[0])
        self.assertFalse(admit_map_context(obs,**dict(args,forecast_stage='before_draft'))[0])
        self.assertFalse(admit_map_context(dict(obs,grade='primary_league_announcement'),**args)[0])

    def test_future_unknown_time_and_wrong_game_rejected(self):
        obs=dict(grade='primary_fixture_observation',fixture_id='X',game_number=1,
                 variant='dangerous_grass',source_url='https://example.test/vod',known_at_utc='2026-01-01T10:00:00Z')
        args=dict(fixture_id='X',game_number=1,forecast_stage='after_map_reveal',cutoff='2026-01-01T09:59:00Z')
        self.assertFalse(admit_map_context(obs,**args)[0])
        self.assertFalse(admit_map_context(dict(obs,known_at_utc='2026-01-01T09:00:00'),**args)[0])
        self.assertFalse(admit_map_context(dict(obs,known_at_utc=''),**args)[0])
        self.assertFalse(admit_map_context(obs,**dict(args,game_number=2))[0])

    def test_unknown_map_distribution_is_not_assumed_uniform(self):
        result=map_scenario_summary({'a':.2,'b':.8})
        self.assertEqual((result['minimum'],result['maximum']),(.2,.8))
        self.assertIsNone(result['weighted_probability'])
        self.assertAlmostEqual(map_scenario_summary({'a':.2,'b':.8},{'a':.75,'b':.25})['weighted_probability'],.35)

    def test_invalid_or_partial_mixture_rejected(self):
        for p,w in [({'a':.2,'b':.8},{'a':1}),({'a':.2},{'a':2}),
                    ({'a':float('nan')},None),({'a':.2},{'a':-1}),({'a':1.2},None)]:
            with self.assertRaises(ValueError):map_scenario_summary(p,w)


if __name__ == '__main__':
    unittest.main(verbosity=2)
