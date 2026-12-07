"""Behavioral checks for evidence integration, not model-accuracy tests."""
import unittest
from copy import deepcopy
from continue_research import ROOT, V2, SUPPLEMENT, read, review_score, review_player_candidate


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matches = read(ROOT/'csv_data/matches.csv')
        cls.claims = read(V2/'data/evidence/s5_contemporary_score_claims.csv')
        cls.broadcast = read(SUPPLEMENT/'evidence/claims.csv')
        cls.participants = read(V2/'data/curated/player_hero_observations.csv')

    def test_claims_cover_54_distinct_scores_including_all_ten_playoffs(self):
        result = [review_score(c, self.matches) for c in self.claims]
        self.assertEqual(len({r['legacy_match_id'] for r in result}), 54)
        self.assertTrue(all(r['score_agrees'] for r in result))
        self.assertEqual(sum(r['stage'] == 'Playoffs' for r in result), 10)
        self.assertTrue(all(r['exact_event_date_verified'] == 'False' for r in result))

    def test_reversing_team_perspective_keeps_score_meaning(self):
        claim = deepcopy(self.claims[0])
        claim['source_team_a'], claim['source_team_b'] = claim['source_team_b'], claim['source_team_a']
        claim['source_score_a'], claim['source_score_b'] = claim['source_score_b'], claim['source_score_a']
        self.assertTrue(review_score(claim, self.matches)['score_agrees'])

    def test_bad_score_is_reported_without_losing_the_fixture(self):
        claim = dict(self.claims[0], source_score_a='1')
        result = review_score(claim, self.matches)
        self.assertTrue(result['legacy_match_id'])
        self.assertEqual(result['review_status'], 'score_conflict')

    def test_same_opponents_different_stage_do_not_match(self):
        claim = dict(self.claims[0], stage='Playoffs')
        self.assertEqual(review_score(claim, self.matches)['review_status'], 'no_unique_fixture_in_source_window')

    def test_ambiguity_and_wrong_window_fail_closed(self):
        result = review_score(self.claims[0], self.matches + self.matches)
        self.assertEqual(result['review_status'], 'no_unique_fixture_in_source_window')
        claim = dict(self.claims[0], source_window_start='2021-01-01', source_window_end='2021-01-02')
        self.assertEqual(review_score(claim, self.matches)['review_status'], 'no_unique_fixture_in_source_window')

    def test_two_blank_candidates_preserve_raw_and_exclude_training(self):
        before = deepcopy(self.participants)
        result = [review_player_candidate(c, self.participants) for c in self.broadcast[:2]]
        self.assertEqual({r['game_number'] for r in result}, {'2', '3'})
        self.assertTrue(all(r['raw_hero'] == '' and r['candidate_hero'] == 'Khaleed' for r in result))
        self.assertTrue(all(not r['training_admitted'] and not r['preseries_eligible'] for r in result))
        self.assertEqual(before, self.participants)

    def test_nonblank_conflict_retained(self):
        obs = deepcopy(self.participants)
        for row in obs:
            if row['player'] == 'Tracyy' and row['game_number'] == '2':
                row['hero'] = 'Gloo'
        result = review_player_candidate(self.broadcast[0], obs)
        self.assertTrue(result['conflict'])
        self.assertEqual(result['raw_hero'], 'Gloo')

    def test_team_draft_cannot_become_player_hero(self):
        with self.assertRaisesRegex(ValueError, 'Team draft'):
            review_player_candidate(self.broadcast[2], self.participants)


if __name__ == '__main__':
    unittest.main(verbosity=2)
