import json
import unittest
from continue_research import ROOT,V2,read
from evidence_inventory import raw_coverage,s4_records


class InventoryTests(unittest.TestCase):
    def test_current_raw_shortfalls_are_conditional_not_external_certification(self):
        rows=raw_coverage(read(ROOT/'csv_data/matches.csv'),read(ROOT/'csv_data/games.csv'))
        self.assertEqual(sum(r['missing_map_rows_against_original_declared_scores'] for r in rows),339)
        self.assertEqual(sum(r['series_with_fewer_maps_than_declared'] for r in rows),151)
        self.assertEqual({r['season'] for r in rows if r['missing_map_rows_against_original_declared_scores']},{1,2,3})
        self.assertTrue(all(r['scope']=='raw_file_structure_only_not_external_truth' for r in rows))

    def test_zero_internal_shortfall_does_not_prove_final_exists(self):
        ms=read(ROOT/'csv_data/matches.csv');gs=read(ROOT/'csv_data/games.csv')
        s4=next(r for r in raw_coverage(ms,gs) if r['season']==4)
        self.assertEqual(s4['missing_map_rows_against_original_declared_scores'],0)
        self.assertFalse(any(m['season']=='4' and m['stage']=='Playoffs' and
                             {m['team_a_name'],m['team_b_name']}=={'Sunsparks','ONIC PH'} and
                             {int(m['series_score_a']),int(m['series_score_b'])}=={2,3} for m in ms))

    def test_excess_maps_cannot_cancel_missing_maps_in_another_series(self):
        ms=[dict(match_id=k,season='1',series_score_a='2',series_score_b='0') for k in ['a','b']]
        gs=[dict(match_id='a',season='1') for _ in range(4)]
        r=raw_coverage(ms,gs)[0]
        self.assertEqual((r['missing_map_rows_against_original_declared_scores'],r['excess_linked_map_rows']),(2,2))

    def test_valid_draw_is_counted_without_binary_target_assumptions(self):
        m=[dict(match_id='draw',season='1',series_score_a='1',series_score_b='1')]
        r=raw_coverage(m,[])[0]
        self.assertEqual(r['maps_declared_by_valid_original_scores'],2)
        self.assertEqual(r['invalid_original_score_rows'],0)

    def test_negative_or_malformed_scores_not_used_as_expected_map_counts(self):
        ms=[dict(match_id=k,season='1',series_score_a=a,series_score_b=b)
            for k,a,b in [('a','-1','2'),('b','oops','2')]]
        r=raw_coverage(ms,[])[0]
        self.assertEqual(r['invalid_original_score_rows'],2)
        self.assertEqual(r['maps_declared_by_valid_original_scores'],0)

    def test_s4_recovery_preserves_evidence_grade_and_unknown_fields(self):
        claim=json.loads((V2/'data/evidence/s4_final_sequence_claim.json').read_text())
        series,maps=s4_records(claim)
        self.assertEqual(len(maps),5)
        self.assertEqual([m['winner'] for m in maps],['ONIC PH']*2+['Sunsparks']*3)
        self.assertTrue(all(m['evidence_grade']==claim['evidence_grade'] for m in maps))
        self.assertTrue(all(not m['training_admitted'] and m['blue_team']=='' and m['exact_known_at_utc']=='' for m in maps))
        self.assertEqual(series[0]['raw_merge_status'],'unresolved_legacy_round_do_not_merge')

    def test_same_score_different_order_is_not_the_sourced_reverse_sweep(self):
        c=json.loads((V2/'data/evidence/s4_final_sequence_claim.json').read_text())
        c['winners']=['Sunsparks','ONIC PH','Sunsparks','ONIC PH','Sunsparks']
        with self.assertRaisesRegex(ValueError,'reverse sweep'):s4_records(c)

    def test_wrong_winner_or_score_cannot_be_promoted(self):
        c=json.loads((V2/'data/evidence/s4_final_sequence_claim.json').read_text())
        c['winners'][0]='Bren Esports'
        with self.assertRaises(ValueError):s4_records(c)
        c['score_a']=2
        with self.assertRaises(ValueError):s4_records(c)


if __name__=='__main__':unittest.main(verbosity=2)
