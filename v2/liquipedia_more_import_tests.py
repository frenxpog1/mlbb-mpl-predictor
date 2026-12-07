"""Tests for liquipedia_more_import.py (2026-12-06). Run: python -I liquipedia_more_import_tests.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import liquipedia_more_import as lm  # noqa: E402
import liquipedia_import_tests as lt  # noqa: E402

ROOTS = {'Women\'s Invitational/2025': ['Tournaments', 'S-Tier Tournaments'],
         'Some Cup/2022': ['Tournaments', 'C-Tier Tournaments'],
         'MPL/Philippines/Season 16': ['Tournaments', 'A-Tier Tournaments'],
         'MDL/Philippines/Season 5': ['Tournaments', 'B-Tier Tournaments']}
ALL = ['Women\'s Invitational/2025/Group Stage', 'Women\'s Invitational/2025/Statistics', 'Some Cup/2022/Playoffs',
       'MPL/Philippines/Season 16/Regular Season', 'MDL/Philippines/Season 5/Playoffs', 'Random Player', 'Some Cup/2022']


class More(unittest.TestCase):
    def test_select(self):
        got = lm.select_titles(ROOTS, ALL, done={'Some Cup/2022'})
        self.assertEqual(got, ["Women's Invitational/2025", "Women's Invitational/2025/Group Stage",
                               'Some Cup/2022/Playoffs'])  # core/extra/stats/done/non-tournament excluded, newest first

    def test_classify(self):
        m = lm.classify_more("Women's Invitational/2025/Group Stage", ROOTS)
        self.assertEqual((m['tournament'], m['stage'], m['stage_type'], m['tier'], m['season']),
                         ("Women's Invitational/2025", 'Group Stage', 'main', 'S-Tier Tournaments', 2025))
        self.assertIsNone(lm.classify_more('MPL/Philippines/Season 16/Regular Season', ROOTS))

    def test_parse(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'pages').mkdir()
            for i, t in enumerate(['Some Cup/2022/Playoffs', 'Some Cup/2022', 'MDL/Philippines/Season 5']):
                txt = lt.SAMPLE if i != 1 else 'no matches here'
                (Path(d) / 'pages' / f'{i}.json').write_text(json.dumps(dict(title=t, revid=1, wikitext=txt)))
            rp = Path(d) / 'roots.json'; rp.write_text(json.dumps(ROOTS))
            out = lm.OUT; lm.OUT = Path(d) / 'out'
            try:
                s = lm.main(d, rp)
            finally:
                lm.OUT = out
        self.assertEqual((s['tournaments'], s['series_rows'], s['maps']), (1, 2, 2))


if __name__ == '__main__':
    unittest.main()
