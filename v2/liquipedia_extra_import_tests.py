"""Tests for liquipedia_extra_import.py (2026-12-05). Run: python -I liquipedia_extra_import_tests.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import liquipedia_extra_import as le  # noqa: E402
import liquipedia_import_tests as lt  # noqa: E402


class Classify(unittest.TestCase):
    def test_core_pages_left_to_core_import(self):
        self.assertIsNone(le.classify_extra('MPL/Philippines/Season 16/Regular Season'))
        self.assertIsNone(le.classify_extra('M6 World Championship'))

    def test_families(self):
        m = le.classify_extra('MDL/Philippines/Season 5')
        self.assertEqual((m['league'], m['kind'], m['season'], m['stage_type']), ('MDL Philippines', 'development', 5, 'main'))
        m = le.classify_extra('ESL/Snapdragon Pro Series/Season 5/APAC/Challenge Finals/Group Stage')
        self.assertEqual((m['tournament'], m['stage'], m['kind']),
                         ('ESL/Snapdragon Pro Series/Season 5/APAC', 'Challenge Finals/Group Stage', 'third_party'))
        self.assertEqual(le.classify_extra('Southeast Asian Games/2025/Men/Group Stage')['tournament'],
                         'Southeast Asian Games/2025/Men')
        self.assertEqual(le.classify_extra('SIBOL National Team Selection/SEA Games 2025/Men/Final Stage')['kind'], 'national')
        self.assertEqual(le.classify_extra('MCT/2026/Southeast Asia')['kind'], 'circuit')

    def test_skips(self):
        self.assertIsNone(le.classify_extra('MDL/Philippines/Season 5/Statistics'))
        self.assertIsNone(le.classify_extra('Some Player'))


class EndToEnd(unittest.TestCase):
    def test_run_writes_separate_layer(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'pages').mkdir()
            for i, t in enumerate(['MDL/Philippines/Season 5', 'MPL/Indonesia/Season 18/Regular Season']):
                (Path(d) / 'pages' / f'{i}.json').write_text(json.dumps(dict(title=t, revid=1, wikitext=lt.SAMPLE)))
            out = le.OUT
            le.OUT = Path(d) / 'out'
            try:
                s = le.main(d)
            finally:
                le.OUT = out
            self.assertEqual(s['pages_in_scope'], 1)  # the MPL page stays in the core layer
            self.assertEqual(s['by_kind']['development']['series'], 2)
            self.assertTrue((Path(d) / 'out/series.csv').exists())


if __name__ == '__main__':
    unittest.main()
