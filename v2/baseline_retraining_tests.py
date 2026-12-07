"""Versioned baseline training contracts; tests never write to the real ledger."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import series_forecast as sf


def fixture_data():
    fixtures=pd.DataFrame([
        dict(season=9,date='2022-03-13',source_fixture_id='b2e8cb0e-6eba-4152-8c26-fccf93360194',
             canonical_key='award',team_a_code='tlph',team_b_code='nxpe',score_a=2,score_b=0),
        dict(season=9,date='2022-03-14',source_fixture_id='played',canonical_key='played',
             team_a_code='tlph',team_b_code='nxpe',score_a=2,score_b=1)])
    obs=pd.DataFrame(columns=['source_fixture_id','date','team_code','player','game_number'])
    return fixtures,obs


class BaselineTrainingTests(unittest.TestCase):
    def test_correct_row_count_and_saved_training_membership(self):
        with tempfile.TemporaryDirectory() as d, patch.object(sf,'load_data',return_value=fixture_data()), contextlib.redirect_stdout(io.StringIO()):
            path=Path(d)/'model.pkl';meta=sf.train(path)
            self.assertEqual(meta['source_series'],2)
            self.assertEqual(meta['training_series'],1)
            self.assertEqual(meta['excluded_series_keys'],['award'])
            frame=pd.read_csv(path.parent/'training_features.csv')
            self.assertEqual(frame.match_id.tolist(),['played'])
            self.assertEqual(sf.sha(path.parent/'training_features.csv'),meta['training_features_sha256'])
            self.assertEqual(json.loads(path.with_suffix('.json').read_text())['model_sha256'],sf.sha(path))

    def test_existing_version_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'model.pkl';path.write_bytes(b'old-version')
            with patch.object(sf,'load_data') as loader:
                with self.assertRaises(FileExistsError): sf.train(path)
                loader.assert_not_called()
            self.assertEqual(path.read_bytes(),b'old-version')

    def test_inputs_changing_during_fit_cannot_publish_a_model(self):
        with tempfile.TemporaryDirectory() as d, patch.object(sf,'load_data',return_value=fixture_data()), patch.object(sf,'snapshot_hash',side_effect=['before','after']):
            path=Path(d)/'model.pkl'
            with self.assertRaisesRegex(ValueError,'Inputs changed'): sf.train(path)
            self.assertFalse(path.exists())


if __name__=='__main__': unittest.main()
