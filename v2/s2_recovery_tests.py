import json
import unittest
from copy import deepcopy
from collections import Counter
from continue_research import ROOT, V2, read
from recover_s2_playoffs import recover, validate_sources


class S2RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claims=read(V2/'data/evidence/early_playoff_round_claims.csv')
        cls.seqs=read(V2/'data/evidence/s2_primary_map_sequences.csv')
        cls.legacy=read(ROOT/'csv_data/matches.csv')
        cls.games=read(ROOT/'csv_data/games.csv')

    def test_complete_primary_playoff_subset_and_missing_final(self):
        series,maps=recover(self.claims,self.seqs,self.legacy,self.games)
        self.assertEqual((len(series),len(maps)),(10,26))
        self.assertEqual(sum(not r['legacy_match_id'] for r in series),1)
        final=next(r for r in series if r['round']=='grand_final')
        self.assertEqual((final['team_a'],int(final['score_a']),int(final['score_b'])),('Cignal Ultra',3,1))
        self.assertEqual([r['winner'] for r in maps if r['fixture_id']==final['fixture_id']],
                         ['Bren Esports','Cignal Ultra','Cignal Ultra','Cignal Ultra'])

    def test_round_keys_keep_same_day_rematch_distinct(self):
        series,_=recover(self.claims,self.seqs,self.legacy,self.games)
        upper=next(r for r in series if r['round']=='upper_final')
        final=next(r for r in series if r['round']=='grand_final')
        self.assertEqual(upper['date'],final['date'])
        self.assertNotEqual(upper['fixture_id'],final['fixture_id'])
        self.assertEqual(len({r['fixture_id'] for r in series}),10)
        self.assertNotEqual(upper['team_a_key'],'s2_aether_main')

    def test_missing_inputs_remain_unknown_and_training_off(self):
        series,maps=recover(self.claims,self.seqs,self.legacy,self.games)
        self.assertTrue(all(not r['training_admitted'] for r in series+maps))
        self.assertTrue(all(not r['patch_version'] and not r['actual_end'] for r in series))
        for row in maps:
            for key in ['blue_team','red_team','duration_seconds','draft','lineup','exact_known_at_utc']:
                self.assertEqual(row[key],'')

    def test_sequence_score_and_possible_winner_validated(self):
        seqs=deepcopy(self.seqs)
        seqs[0]['winner_sequence']=json.dumps(['Cignal Ultra','Execration','Bren Esports'])
        with self.assertRaisesRegex(ValueError,'team set'):validate_sources(self.claims,seqs)
        seqs[0]['winner_sequence']=json.dumps(['Execration','Bren Esports','Execration'])
        with self.assertRaisesRegex(ValueError,'reconcile'):validate_sources(self.claims,seqs)

    def test_no_games_after_clinching_the_series(self):
        seqs=deepcopy(self.seqs)
        seqs[0]['winner_sequence']=json.dumps(['Bren Esports','Bren Esports','Execration'])
        with self.assertRaisesRegex(ValueError,'already ended'):validate_sources(self.claims,seqs)

    def test_duplicate_and_unrelated_source_not_admitted(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):validate_sources(self.claims,self.seqs+[self.seqs[0]])
        seqs=deepcopy(self.seqs);seqs[0]['source_url']='https://example.test/unrelated'
        with self.assertRaisesRegex(ValueError,'lineage'):validate_sources(self.claims,seqs)

    def test_comparison_preserves_raw_map_disagreement(self):
        old=[dict(match_id='fde8af4c-09e9-4d9d-bdc6-719cb09ca448',game_number='1',
                  id='synthetic-original-map',map_winner='Execration')]
        _,maps=recover(self.claims,self.seqs,self.legacy,old)
        row=maps[0]
        self.assertEqual(row['comparison'],'conflict')
        self.assertEqual(row['legacy_winner'],'Execration')
        self.assertEqual(row['winner'],'Bren Esports')
        self.assertEqual(old[0]['map_winner'],'Execration')

    def test_recovery_is_deterministic_and_does_not_mutate_inputs(self):
        before=deepcopy((self.claims,self.seqs,self.legacy,self.games))
        first=recover(self.claims,self.seqs,self.legacy,self.games)
        second=recover(self.claims,self.seqs,self.legacy,self.games)
        self.assertEqual(first,second)
        self.assertEqual(before,(self.claims,self.seqs,self.legacy,self.games))
        for fixture in first[0]:
            numbers=[r['game_number'] for r in first[1] if r['fixture_id']==fixture['fixture_id']]
            self.assertEqual(numbers,list(range(1,len(numbers)+1)))


if __name__=='__main__':unittest.main(verbosity=2)
