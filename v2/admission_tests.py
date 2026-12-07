import copy,hashlib,tempfile,unittest
from pathlib import Path
from data_admission import BASE,EXT,S2,S2MAP,RECENT,S4,S4MAP,S5,PLAYERS,PATCH,CHANGES,LAYERS,V,audit,run


def fixture():
    return dict(season='17',date='2026-03-20',team_a_code='a',team_b_code='b',score_a='2',score_b='1',
                source_fixture_id='f1',canonical_key='day|a2|b1',source_url='https://example.test/f1',
                verification='official_schedule_observation')


def layers():
    data={p:[] for p in LAYERS};data[BASE]=[fixture()];return data


class AdmissionTests(unittest.TestCase):
    def test_existing_baseline_retained_but_never_newly_admitted(self):
        d=audit(layers())[0]
        self.assertEqual(d['decision'],'retained_existing_baseline')
        self.assertFalse(d['new_training_admitted']);self.assertFalse(d['prospective_feature_certified'])

    def test_extended_duplicate_is_not_independent_evidence(self):
        x=layers();x[EXT]=[fixture()]
        self.assertEqual(audit(x)[1]['decision'],'duplicate_existing_baseline')

    def test_conflicting_score_and_canonical_alias_quarantined(self):
        for field,value in [('score_a','3'),('canonical_key','different'),('date','2026-03-21')]:
            x=layers();r=fixture();r[field]=value;x[EXT]=[r]
            self.assertEqual(audit(x)[1]['decision'],'quarantined')

    def test_invalid_targets_dates_and_sources_never_retained(self):
        for field,value in [('score_a','nan'),('score_a','1'),('score_b','1.5'),('season','bad'),('date','bad'),('source_url','http://bad'),('team_b_code','a')]:
            x=layers();x[BASE][0][field]=value
            self.assertEqual(audit(x)[0]['decision'],'quarantined')

    def test_duplicate_baseline_rows_both_quarantined(self):
        x=layers();x[BASE].append(fixture())
        self.assertEqual([r['decision'] for r in audit(x)],['quarantined']*2)

    def test_new_season_and_unknown_grade_are_held(self):
        x=layers();r=fixture();r.update(season='6',source_fixture_id='s6',canonical_key='s6');x[EXT]=[r]
        self.assertEqual(audit(x)[1]['decision'],'review_required')
        x=layers();x[BASE][0]['verification']='unrecognized'
        self.assertEqual(audit(x)[0]['decision'],'review_required')

    def test_map_sequence_counts_and_winners_must_match(self):
        x=layers();x[RECENT]=[dict(source_fixture_id='f1',season='17',date='2026-03-20',game_number=str(i),winner=w,
            source_url='https://example.test/map',evidence_grade='secondary') for i,w in enumerate(['a','b','a'],1)]
        self.assertTrue(all(r['decision']=='review_required' for r in audit(x)[1:]))
        for mutate in ['duplicate','wrong_winner','wrong_date','unlinked']:
            bad=copy.deepcopy(x)
            if mutate=='duplicate':bad[RECENT][1]['game_number']='1'
            if mutate=='wrong_winner':bad[RECENT][1]['winner']='c'
            if mutate=='wrong_date':bad[RECENT][1]['date']='2026-03-21'
            if mutate=='unlinked':bad[RECENT][1]['source_fixture_id']='orphan'
            self.assertTrue(any(r['decision']=='quarantined' for r in audit(bad)[1:]))

    def test_s4_cannot_be_promoted_by_training_flag(self):
        x=layers();x[S4]=[dict(fixture_id='s4',training_admitted='True',source_url='https://example.test/final')]
        self.assertEqual(audit(x)[1]['decision'],'quarantined')

    def test_claim_is_not_new_fixture(self):
        x=layers();x[S5]=[dict(evidence_id='claim',source_url='https://example.test/report')]
        self.assertEqual(audit(x)[1]['decision'],'corroboration_only')

    def test_participant_missing_hero_preserved_and_wrong_team_quarantined(self):
        x=layers();p=dict(season='17',source_fixture_id='f1',date='2026-03-20',team_code='a',player='p',hero='',source_url='https://example.test/p')
        x[PLAYERS]=[p];before=copy.deepcopy(x);r=audit(x)[1]
        self.assertEqual(x,before);self.assertIn('missing_hero',r['reasons']);self.assertEqual(r['decision'],'review_required')
        p['team_code']='c';self.assertEqual(audit(x)[1]['decision'],'quarantined')

    def test_patch_claim_never_admitted_without_fixture_cutoff_gate(self):
        x=layers();x[PATCH]=[dict(source_fixture_id='f1',verification='tournament_patch_confirmed',source_url='https://example.test/patch')]
        self.assertFalse(audit(x)[1]['prospective_feature_certified'])

    def test_missing_layer_fails_closed(self):
        x=layers();del x[PATCH]
        with self.assertRaises(ValueError):audit(x)

    def test_multiple_source_urls_are_parsed_without_losing_lineage(self):
        x=layers();x[S5]=[dict(source_url='https://example.test/a ; https://example.test/b')]
        self.assertEqual(audit(x)[1]['decision'],'corroboration_only')
        self.assertIn('https://example.test/b',audit(x)[1]['source_urls_json'])
        x[S5][0]['source_url']+=' ; http://bad'
        self.assertEqual(audit(x)[1]['decision'],'quarantined')

    def test_invalid_primary_series_does_not_pass_on_grade_alone(self):
        x=layers();x[S2]=[dict(fixture_id='primary',source_url='https://example.test/p',verification='primary_league_narrative')]
        self.assertEqual(audit(x)[1]['decision'],'quarantined')

    def test_output_cannot_overwrite_evidence(self):
        with self.assertRaises(ValueError):run(output=V/'data/curated')

    def test_changed_frozen_snapshot_requires_explicit_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for p in LAYERS:
                destination=root/p;destination.parent.mkdir(parents=True,exist_ok=True)
                destination.write_bytes((V/p).read_bytes())
            p=root/BASE;p.write_bytes(p.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'Frozen baseline differs'):run(root)
            self.assertFalse((root/'outputs/data_admission').exists())

    def test_real_inventory_is_deterministic_and_inputs_unchanged(self):
        before={p:hashlib.sha256((V/p).read_bytes()).hexdigest() for p in LAYERS}
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'audit';s=run(output=out);first=(out/'decisions.csv').read_bytes()
            self.assertEqual(s['new_training_rows_admitted'],0)
            self.assertEqual(s['decisions']['retained_existing_baseline'],779)
            self.assertEqual(s['decisions']['duplicate_existing_baseline'],779)
            self.assertEqual(s['layers'][PATCH]['rows'],0)
            self.assertEqual(s,run(output=out));self.assertEqual(first,(out/'decisions.csv').read_bytes())
        self.assertEqual(before,{p:hashlib.sha256((V/p).read_bytes()).hexdigest() for p in LAYERS})


if __name__=='__main__':unittest.main(verbosity=2)
