import copy,unittest
import pandas as pd
from evidence_quality import draft_issue,roster_issue,complete_hero_history,V
from data_admission import audit,LAYERS,DERIVED,S2REG,CANDIDATES,BASE,PRIMARY_REVIEW


def participants():
    return pd.DataFrame([dict(season=1,source_fixture_id='f',date='2020-01-01',game_number=1,team_code=t,
        player=f'{t}{i}',hero=f'hero{t}{i}',source_url='https://example.test/f') for t in ['a','b'] for i in range(5)])


def fixtures():return pd.DataFrame([dict(season=1,source_fixture_id='f',date='2020-01-01',team_a_code='a',team_b_code='b',score_a=2,score_b=0)])


class QualityTests(unittest.TestCase):
    def test_draft_duplicates_missing_and_cross_side_duplicates_rejected(self):
        d={'blue':[f'a{i}' for i in range(5)],'red':[f'b{i}' for i in range(5)]}
        self.assertEqual(draft_issue(d),'')
        e=copy.deepcopy(d);e['red'][0]='a0';self.assertEqual(draft_issue(e),'hero_repeated_between_teams')
        e=copy.deepcopy(d);e['blue'][1]='a0';self.assertEqual(draft_issue(e),'duplicate_hero_within_team')
        e=copy.deepcopy(d);e['red'].pop();self.assertEqual(draft_issue(e),'incomplete_team_draft')
        self.assertTrue(draft_issue('not json'))

    def test_empty_or_duplicate_rosters_cannot_supply_player_features(self):
        self.assertTrue(roster_issue('[]'));self.assertTrue(roster_issue(['p']*5))
        self.assertEqual(roster_issue([f'p{i}' for i in range(5)]),'')

    def test_complete_map_retained_and_missing_hero_excludes_both_teams(self):
        obs=participants();self.assertEqual(len(complete_hero_history(fixtures(),obs,conflicts=set())),10)
        obs.loc[0,'hero']='';original=obs.copy(deep=True)
        clean,d=complete_hero_history(fixtures(),obs,conflicts=set(),with_decisions=True)
        self.assertTrue(clean.empty);self.assertFalse(d[0]['hero_history_eligible'])
        self.assertFalse(d[0]['upcoming_roster_certified']);pd.testing.assert_frame_equal(obs,original)

    def test_unlinked_invalid_number_wrong_team_and_duplicate_player_held(self):
        for field,value in [('source_fixture_id','bad'),('game_number',3),('team_code','unrelated'),('player','a1')]:
            obs=participants();obs.loc[0,field]=value
            self.assertTrue(complete_hero_history(fixtures(),obs,conflicts=set()).empty)

    def test_known_source_conflict_excludes_map_even_when_shape_valid(self):
        self.assertTrue(complete_hero_history(fixtures(),participants(),conflicts={('f',1)}).empty)

    def test_participant_row_order_is_preserved(self):
        obs=participants().sample(frac=1,random_state=1).reset_index(drop=True)
        pd.testing.assert_frame_equal(obs,complete_hero_history(fixtures(),obs,conflicts=set()))

    def test_derived_unknown_order_and_patch_guess_never_promoted(self):
        layers={p:[] for p in LAYERS}
        common=dict(match_id='m',season='1',team_a='a',team_b='b',series_score='2-1',
                    evidence_grade='derived_from_legacy_series_score_not_observed',training_admitted='False')
        layers[DERIVED]=[dict(common,game_number='1',inferred_map_winner='',status='order_unknown'),
                         dict(common,game_number='3',inferred_map_winner='a',status='forced_by_series_score')]
        layers[CANDIDATES]=[dict(source_url='https://example.test/patch',patch_version_guess='1.5.16',verification='tournament_patch_confirmed')]
        r=audit(layers);self.assertEqual([x['decision'] for x in r],['unresolved_map_order','derived_not_observed','review_required'])
        self.assertFalse(any(x['new_training_admitted'] or x['prospective_feature_certified'] for x in r))
        layers[DERIVED][0].update(inferred_map_winner='a',status='forced_by_series_score')
        self.assertEqual(audit(layers)[0]['decision'],'quarantined')

    def test_same_map_evidence_is_flagged_and_legacy_conflict_is_quarantined(self):
        layers={p:[] for p in LAYERS}
        layers[DERIVED]=[dict(match_id='m',season='2',team_a='a',team_b='b',series_score='2-0',game_number='1',
            inferred_map_winner='a',status='forced_by_series_score',evidence_grade='derived_from_legacy_series_score_not_observed',training_admitted='False')]
        layers[S2REG]=[dict(legacy_match_id='m',team_a='a',team_b='b',series_score='2-0',game_number='1',map_winner='a',source_url='https://example.test/report')]
        self.assertTrue(all('same_map_has_another_evidence_record' in r['reasons'] for r in audit(layers)))
        parents=[dict(match_id='m',team_a_name='a',team_b_name='b',series_score_a='0',series_score_b='2')]
        self.assertTrue(all(r['decision']=='quarantined' for r in audit(layers,parents)))

    def test_real_complete_map_policy(self):
        fx=pd.read_csv(V/'data/curated/verified_series.csv',keep_default_na=False)
        obs=pd.read_csv(V/'data/curated/player_hero_observations.csv',keep_default_na=False)
        clean,d=complete_hero_history(fx,obs,with_decisions=True)
        self.assertEqual(len(clean),3380);self.assertEqual(sum(x['hero_history_eligible'] for x in d),338)
        self.assertEqual(sum(not x['hero_history_eligible'] for x in d),3)

    def test_primary_review_is_corroboration_only_and_conflicting_score_rejected(self):
        layers={p:[] for p in LAYERS}
        layers[BASE]=[dict(season='17',date='2026-03-20',team_a_code='a',team_b_code='b',score_a='2',score_b='1',
            source_fixture_id='f',canonical_key='key',source_url='https://example.test/fixture',verification='official_schedule_observation')]
        layers[PRIMARY_REVIEW]=[dict(season='17',month_day='03-20',team_a_code='a',team_b_code='b',source_score_a='2',source_score_b='1',
            canonical_key='key',status='primary_display_agrees',source_url='https://example.test/source')]
        r=audit(layers)[-1];self.assertEqual(r['decision'],'corroboration_only');self.assertFalse(r['new_training_admitted'])
        layers[PRIMARY_REVIEW][0]['source_score_a']='0'
        self.assertEqual(audit(layers)[-1]['decision'],'quarantined')


if __name__=='__main__':unittest.main(verbosity=2)
