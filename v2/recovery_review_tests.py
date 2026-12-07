import unittest
import tempfile
import json
from pathlib import Path
import pandas as pd
from recovery_review import E, V, compare, parse_regular, read_narratives, corroborate_series
from data_admission import BASE, LAYERS, S8_REVIEW, audit


class RecoveryTests(unittest.TestCase):
    def test_source_capture_has_56_unique_regular_fixtures(self):
        rows = parse_regular((E / 's8_oneesports.html').read_text())
        self.assertEqual(len(rows), 56)
        self.assertTrue(all(not r['new_training_admitted'] for r in rows))

    def test_reversed_teams_preserve_score_meaning(self):
        rows = [dict(date='2021-08-27', team_a_code='onic', team_b_code='tlph', score_a=2, score_b=0)]
        fx = pd.DataFrame([dict(season=8, date='2021-08-27', team_a_code='tlph', team_b_code='onic',
                                score_a=0, score_b=2, source_fixture_id='f')])
        self.assertEqual(compare(rows, fx)[0]['comparison'], 'agree')
        fx.loc[0, 'score_a'] = 1
        self.assertEqual(compare(rows, fx)[0]['comparison'], 'score_conflict')
        self.assertEqual(compare(rows, pd.concat([fx, fx]))[0]['comparison'], 'ambiguous')

    def test_unknown_team_or_result_fails_closed(self):
        html = '<table><tr><td>AUGUST 27 (FRIDAY)</td></tr><tr><td>unknown</td><td>2 – 0</td><td>ECHO</td></tr></table>'
        with self.assertRaises(ValueError): parse_regular(html)

    def test_conflicts_remain_visible(self):
        rows = parse_regular((E / 's8_oneesports.html').read_text())
        fx = pd.read_csv(V / 'data/curated/verified_series.csv', keep_default_na=False)
        result = compare(rows, fx)
        bad = {(r['date'], r['source_team_a'], r['source_team_b']) for r in result if r['comparison'] == 'score_conflict'}
        self.assertEqual(bad, {('2021-08-27', 'ONIC PH', 'ECHO'), ('2021-09-11', 'ONIC PH', 'RSG PH')})
        self.assertEqual(sum(r['comparison'] == 'agree' for r in result), 54)

    def test_all_64_covered_without_promoting_reports_to_primary(self):
        fx = pd.read_csv(V / 'data/curated/verified_series.csv', keep_default_na=False)
        all_claims, ledger = corroborate_series(parse_regular((E / 's8_oneesports.html').read_text()), read_narratives(), fx)
        self.assertEqual(len(all_claims), 66)
        self.assertEqual(len(ledger), 64)
        self.assertEqual(len({r['source_fixture_id'] for r in ledger}), 64)
        self.assertTrue(all(not r['primary_recheck_complete'] and not r['new_training_admitted'] for r in ledger))
        self.assertEqual(sum(r['comparison'] == 'score_conflict' for r in all_claims), 2)

    def test_missing_snapshot_anchor_does_not_count_as_reviewed(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); claim = json.loads((E / 's8_narrative_claims.json').read_text())[0]
            (d / 's8_narrative_claims.json').write_text(json.dumps([claim]))
            (d / claim['snapshot']).write_text('<h1>Title</h1><p>October 21, 2021</p><p>No result available</p>')
            with self.assertRaises(ValueError): read_narratives(d)

    def test_reporting_admission_rejects_conflict_or_scope_upgrade(self):
        import csv
        data = {p: [] for p in LAYERS}
        with (V / BASE).open() as f: data[BASE] = list(csv.DictReader(f))
        with (V / S8_REVIEW).open() as f: claims = list(csv.DictReader(f))
        data[S8_REVIEW] = claims
        output = [r for r in audit(data) if r['layer'] == S8_REVIEW]
        self.assertEqual(sum(r['decision'] == 'corroboration_only' for r in output), 64)
        self.assertEqual(sum(r['decision'] == 'quarantined' for r in output), 2)
        clean = next(r.copy() for r in claims if r['comparison'] == 'agree')
        clean['primary_recheck_complete'] = 'True'; data[S8_REVIEW] = [clean]
        self.assertEqual(audit(data)[-1]['decision'], 'quarantined')

    def test_queue_closes_only_result_scope(self):
        queue = pd.read_csv(V / 'outputs/quality_controls_2026-12-04/repair_queue.csv')
        closed = queue[queue.resolved]
        self.assertEqual(len(closed[closed.kind=='fixture_source_recheck']), 64)
        other=closed[closed.kind!='fixture_source_recheck']
        self.assertTrue(all(other.resolution_scope=='no_play_award;actual_draft_not_applicable'))
        self.assertTrue(all(~closed.primary_results_table_rechecked))
        self.assertTrue(all(closed.resolution_source_url.str.startswith('https://')))
        self.assertEqual(len(queue[~queue.resolved]), len(queue)-len(closed))


if __name__ == '__main__': unittest.main()
