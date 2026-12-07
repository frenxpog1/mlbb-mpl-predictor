import copy,json,unittest
from pathlib import Path
from review_s5_opening import V,ROOT,read,review
from data_admission import audit,LAYERS,BASE,OPENING


class OpeningTests(unittest.TestCase):
    def setUp(self):
        self.claims=json.loads((V/'data/evidence/s5_opening_narratives.json').read_text())
        self.matches=read(ROOT/'csv_data/matches.csv');self.games=read(ROOT/'csv_data/games.csv')
        self.disputes=read(V/'data/evidence/s5_opening_date_disagreements.csv')

    def run_review(self):return review(self.claims,self.matches,self.games,self.disputes)

    def test_real_comparisons_preserve_inputs_and_expose_conflict(self):
        before=copy.deepcopy((self.claims,self.matches,self.games,self.disputes));rows=self.run_review()
        self.assertEqual(len(rows),18)
        self.assertEqual(sum(r['review_status']=='map_winner_corroborated' for r in rows),5)
        conflict=[r for r in rows if r['review_status']=='partial_draft_conflict_or_missing']
        self.assertEqual(len(conflict),1);self.assertEqual(conflict[0]['team'],'Geek Fam PH')
        self.assertIn('Granger',conflict[0]['reported_value']);self.assertIn('Claude',conflict[0]['raw_value'])
        self.assertEqual(before,(self.claims,self.matches,self.games,self.disputes))
        self.assertTrue(all(not r['training_admitted'] and not r['exact_event_date_verified'] for r in rows))

    def test_fixture_linking_does_not_select_by_target_score(self):
        mid='ecfd6809-1cbe-4104-9c2d-cc7f3c41e91f'
        for m in self.matches:
            if m['match_id']==mid:m['series_score_a']='99'
        self.assertEqual(sum(r['claim_type']=='map_winner' for r in self.run_review()),5)

    def test_duplicate_fixture_or_map_never_silently_selected(self):
        self.matches.append(copy.deepcopy(next(r for r in self.matches if r['match_id']=='ecfd6809-1cbe-4104-9c2d-cc7f3c41e91f')))
        with self.assertRaises(ValueError):self.run_review()
        self.matches.pop();self.games.append(copy.deepcopy(next(g for g in self.games if g['id']=='208')))
        self.assertTrue(any(r['review_status']=='map_winner_conflict_or_missing' for r in self.run_review()))

    def test_wrong_winner_and_impossible_narrative_are_detected(self):
        next(g for g in self.games if g['id']=='208')['map_winner']='AP.Bren'
        self.assertTrue(any(r['review_status']=='map_winner_conflict_or_missing' for r in self.run_review()))
        self.claims['series'][0]['winner_sequence']=['AP.Bren','AP.Bren','Sunsparks']
        with self.assertRaisesRegex(ValueError,'continues'):self.run_review()

    def test_wrong_team_and_out_of_range_draft_rejected(self):
        d=self.claims['series'][0]['partial_draft_mentions'][0];d['team']='unrelated'
        with self.assertRaises(ValueError):self.run_review()
        d['team']='AP.Bren';d['game_number']=7
        with self.assertRaises(ValueError):self.run_review()

    def test_announcement_does_not_become_exact_fixture_time(self):
        rows=[r for r in self.run_review() if r['claim_type']=='date_window']
        self.assertEqual(sum(r['review_status']=='raw_date_outside_announced_window' for r in rows),2)
        self.assertTrue(all(not r['exact_event_date_verified'] for r in rows))
        self.assertTrue(all('unpromoted' in r['note'] for r in rows))

    def test_gate_preserves_corroboration_conflict_and_date_categories(self):
        layers={p:[] for p in LAYERS};layers[OPENING]=self.run_review()
        rows=audit(layers)
        self.assertEqual(sum(r['decision']=='corroboration_only' for r in rows),12)
        self.assertEqual(sum(r['decision']=='quarantined' for r in rows),1)
        self.assertEqual(sum(r['decision']=='review_required' for r in rows),5)
        self.assertFalse(any(r['new_training_admitted'] for r in rows))


if __name__=='__main__':unittest.main(verbosity=2)
