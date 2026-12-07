import csv,io,math,tempfile,unittest
from pathlib import Path
from series_forecast import FIELDS,OUTCOME_FIELDS,append_record,parse_ledger
from evaluate_forecasts import evaluate_records,evaluate_files

AS_OF='2026-11-29T00:00:00Z'


def forecast(identifier='first',created='2026-01-01T00:00:00Z',p='.8',a='a',b='b'):
    return dict(forecast_id=identifier,created_at_utc=created,event_start_utc='2026-01-02T12:00:00Z',
                information_cutoff_utc=created,model_sha256='a'*64,data_snapshot_sha256='b'*64,
                task='pre_series_winner_rating_baseline',team_a=a,team_b=b,probability_a=p,
                source_fixture_url='https://example.test/fixture')


def outcome(identifier='first',y='1'):
    return dict(forecast_id=identifier,outcome_observed_at_utc='2026-01-02T14:00:00Z',outcome_a=y,
                outcome_source_url='https://example.test/result')


def csv_text(fields,rows):
    stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(rows)
    return stream.getvalue()


class LedgerTests(unittest.TestCase):
    def test_append_without_trailing_newline_preserves_both_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'f.csv';original=csv_text(FIELDS,[forecast()]).rstrip('\r\n');p.write_text(original)
            append_record(p,FIELDS,forecast('second'))
            self.assertTrue(p.read_bytes().startswith(original.encode()))
            self.assertEqual([r['forecast_id'] for r in parse_ledger(p.read_text(),FIELDS)],['first','second'])

    def test_header_without_newline_and_carriage_return_only_are_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'f.csv';p.write_text(','.join(FIELDS));append_record(p,FIELDS,forecast())
            self.assertEqual(len(parse_ledger(p.read_text(),FIELDS)),1)
        content=csv_text(FIELDS,[forecast()]).replace('\r\n','\r')
        self.assertEqual(len(parse_ledger(content,FIELDS)),1)

    def test_missing_or_extra_fields_rejected_before_new_file_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'f.csv'
            for row in [{'forecast_id':'bad'},{**forecast(),'unexpected':'bad'}]:
                with self.assertRaises(ValueError):append_record(p,FIELDS,row)
                self.assertFalse(p.exists())

    def test_malformed_existing_file_is_not_extended_or_rewritten(self):
        cases=[','.join(FIELDS)+'\nshort,row\n',csv_text(FIELDS,[forecast(),forecast()]),'wrong,header\n']
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'f.csv'
            for content in cases:
                p.write_text(content);before=p.read_bytes()
                with self.assertRaises(ValueError):append_record(p,FIELDS,forecast('new'))
                self.assertEqual(p.read_bytes(),before)

    def test_known_math_and_constant_baseline(self):
        result=evaluate_records([forecast()],[outcome()],AS_OF)
        self.assertEqual(result['metrics']['n'],1)
        self.assertAlmostEqual(result['metrics']['brier'],.04)
        self.assertAlmostEqual(result['metrics']['clipped_log_loss'],-math.log(.8))
        self.assertAlmostEqual(result['constant_50_baseline']['clipped_log_loss'],math.log(2))
        self.assertEqual(sum(b['n'] for b in result['calibration']),1)

    def test_earliest_revision_selected_even_when_later_one_predicts_better(self):
        f=[forecast(p='.2'),forecast('later','2026-01-01T01:00:00Z',p='.99',a='b',b='a')]
        r=evaluate_records(f,[outcome(),outcome('later','0')],AS_OF)
        self.assertEqual(r['selected_first_forecast_ids'],['first'])
        self.assertEqual(r['superseded_revision_ids'],['later'])
        self.assertEqual(r['metrics']['accuracy'],0)
        self.assertAlmostEqual(r['metrics']['brier'],.64)
        self.assertEqual(r['conflicting_outcome_first_forecast_ids'],[])

    def test_later_revision_result_does_not_replace_missing_first_result(self):
        r=evaluate_records([forecast(),forecast('later','2026-01-01T01:00:00Z')],[outcome('later')],AS_OF)
        self.assertIsNone(r['metrics']);self.assertEqual(r['pending_first_forecast_ids'],['first'])

    def test_conflicting_results_for_same_fixture_are_not_scored(self):
        r=evaluate_records([forecast(),forecast('later','2026-01-01T01:00:00Z')],
                           [outcome(),outcome('later','0')],AS_OF)
        self.assertIsNone(r['metrics']);self.assertEqual(r['conflicting_outcome_first_forecast_ids'],['first'])

    def test_backdated_bad_time_and_invalid_probability_forecasts_are_reported(self):
        bad=[{**forecast('late'),'created_at_utc':'2026-01-03T00:00:00Z'},
             forecast('nan',p='nan'),{**forecast('naive'),'created_at_utc':'2026-01-01T00:00:00'}]
        r=evaluate_records(bad,[],AS_OF)
        self.assertEqual(len(r['invalid_forecasts']),3);self.assertIsNone(r['metrics'])

    def test_early_future_and_orphan_results_do_not_create_scores(self):
        bad=[{**outcome(),'outcome_observed_at_utc':'2026-01-02T10:00:00Z'},
             {**outcome(),'outcome_observed_at_utc':'2027-01-01T00:00:00Z'},outcome('orphan')]
        for row in bad:
            r=evaluate_records([forecast()],[row],AS_OF)
            self.assertEqual(len(r['invalid_outcomes']),1);self.assertIsNone(r['metrics'])

    def test_duplicate_results_fail_closed(self):
        with self.assertRaisesRegex(ValueError,'Duplicate outcome'):evaluate_records([forecast()],[outcome(),outcome()],AS_OF)

    def test_empty_files_produce_no_performance_claim_and_are_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'f.csv';o=Path(tmp)/'o.csv'
            f.write_text(csv_text(FIELDS,[]));o.write_text(csv_text(OUTCOME_FIELDS,[]))
            before=f.read_bytes(),o.read_bytes();r=evaluate_files(f,o,AS_OF)
            self.assertEqual(r['status'],'no_scored_prospective_evidence');self.assertIsNone(r['metrics'])
            self.assertEqual(before,(f.read_bytes(),o.read_bytes()))


if __name__=='__main__':unittest.main(verbosity=2)
