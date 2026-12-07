import copy,json,unittest
import pandas as pd
from dataset_legitimacy_audit import compare_primary,V,FRESH


class SourceComparisonTests(unittest.TestCase):
    def setUp(self):
        self.f=pd.DataFrame([dict(season=18,date='2026-08-21',team_a_code='rora',team_b_code='onic',score_a=0,score_b=2,canonical_key='fixture')])
        self.c=[dict(season=18,month_day='21 Aug',team_a_label='RORA',team_b_label='ONIC',score_a=0,score_b=2,source_url='https://ph-mpl.com/',source_header_line=110)]

    def test_source_agreement_and_reversed_perspective(self):
        self.assertEqual(compare_primary(self.f,self.c)[0]['status'],'primary_display_agrees')
        c=copy.deepcopy(self.c);c[0].update(team_a_label='ONIC',team_b_label='RORA',score_a=2,score_b=0)
        self.assertEqual(compare_primary(self.f,c)[0]['status'],'primary_display_agrees')

    def test_conflicting_label_keeps_identity_instead_of_matching_on_score(self):
        self.f.loc[0,['score_a','score_b']]=[2,0]
        r=compare_primary(self.f,self.c)[0]
        self.assertEqual(r['canonical_key'],'fixture');self.assertEqual(r['status'],'score_conflict')

    def test_wrong_date_and_season_do_not_match(self):
        for field,value in [('month_day','22 Aug'),('season',17)]:
            c=copy.deepcopy(self.c);c[0][field]=value
            self.assertEqual(compare_primary(self.f,c)[0]['status'],'no_unique_fixture')

    def test_duplicate_local_candidates_are_not_resolved_using_target_score(self):
        bad=pd.concat([self.f,self.f.assign(score_a=2,score_b=0)],ignore_index=True)
        self.assertEqual(compare_primary(bad,self.c)[0]['status'],'no_unique_fixture')

    def test_duplicate_fresh_claim_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):compare_primary(self.f,self.c+self.c)

    def test_current_full_retrieved_fixture_set(self):
        f=pd.read_csv(V/'data/curated/verified_series.csv',keep_default_na=False)
        c=json.loads(FRESH.read_text())['fixtures'];r=compare_primary(f,c)
        self.assertEqual(len(r),715)
        self.assertTrue(all(x['status']=='primary_display_agrees' for x in r))
        self.assertNotIn(8,{x['season'] for x in r})


if __name__=='__main__':unittest.main(verbosity=2)
