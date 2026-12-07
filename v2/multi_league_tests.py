"""Behavioral tests for multi_league_import.py (2026-12-04). Run: python -I multi_league_tests.py (from v2/)."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multi_league_import as mli  # noqa: E402


def fresh():
    summary, cache = mli.load_dex()
    imp = mli.Importer(summary, cache)
    imp.run()
    return imp


class MultiLeagueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.imp = fresh()

    def status(self, name, scope=None):
        return [c['status'] for c in self.imp.checks if c['check'] == name and (scope is None or c['scope'] == scope)]

    def test_refuses_changed_source(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            for f in mli.BLOBS: shutil.copy(mli.EXT / f, tmp / f)
            with (tmp / 'esports.json').open('ab') as fh: fh.write(b' ')
            old, mli.EXT = mli.EXT, tmp
            with self.assertRaises(ValueError): mli.load_dex()
        finally:
            mli.EXT = old; shutil.rmtree(tmp)

    def test_every_played_series_reconciles_with_its_maps(self):
        self.assertTrue(self.status('series_score_equals_map_wins'))
        self.assertEqual(set(self.status('series_score_equals_map_wins')), {'pass'})
        played = [s for s in self.imp.series if s['status'] == 'played']
        self.assertEqual(len(self.imp.maps), sum(int(s['score1']) + int(s['score2']) for s in played))

    def test_ph_s18_agrees_with_official_fixture_set(self):
        self.assertEqual(self.status('ph_s18_matches_official_fixture_set'), ['pass'])

    def test_regional_teams_with_similar_names_stay_distinct(self):
        ids = {r['team_id'] for r in self.imp.rosters}
        self.assertIn('team falcons', ids); self.assertIn('team falcons ph', ids)
        self.assertIn('onic', ids); self.assertIn('onic philippines', ids)

    def test_score_mismatch_is_flagged_not_fixed(self):
        summary, cache = mli.load_dex()
        imp = mli.Importer(summary, cache)
        page = 'MPL/Malaysia/Season 18/Regular Season'
        m = cache['pages'][page]['analysis']['containers'][0]['matches'][0]
        m['score'] = [m['score'][0] + 1, m['score'][1]] if m['winner'] == 1 else [m['score'][0], m['score'][1] + 1]
        imp.run()
        flagged = [c for c in imp.checks if c['status'] == 'FLAG' and c['check'] == 'series_score_equals_map_wins']
        self.assertEqual(len(flagged), 1)
        row = [s for s in imp.series if s['stage_page'] == page][0]
        self.assertEqual((int(row['score1']), int(row['score2'])), tuple(m['score']))  # recorded as the source says

    def test_undated_repeat_pairings_are_not_called_duplicates(self):
        self.assertEqual(self.status('no_duplicate_series'), ['pass'])
        self.assertEqual(self.status('series_has_date', 'MPL/Philippines/Season 18'), ['FLAG'])

    def test_nothing_admitted(self):
        self.assertFalse(mli.main()['admitted_to_training'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
