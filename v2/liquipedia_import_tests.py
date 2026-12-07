"""Tests for liquipedia_wikitext.py and liquipedia_import.py (2026-12-05).

Run: python -I liquipedia_import_tests.py [/path/to/liquipedia_cache]
Without a cache path only the parser unit tests run; with it, the full import checks run too.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import liquipedia_wikitext as lw  # noqa: E402
import liquipedia_import as li  # noqa: E402

CACHE = sys.argv.pop(1) if len(sys.argv) > 1 else None

SAMPLE = '''{{Matchlist|id=T1|title=Week 1
|M1={{Match|bestof=3
 |opponent1={{TeamOpponent|EVOS|substitutes={{PlayerSubstitutions|{{Substitution|in={{OpponentPlayer|A}}|out=B}}}}}}
 |opponent2={{TeamOpponent|RRQ Hoshi}}
 |date=August 14, 2026 - 15:00 {{abbr/ICT}}
 |map1={{Map|team1side=blue|length=16:51|winner=1|t1h1=a|t1h2=b|t1h3=c|t1h4=d|t1h5=e|t2h1=f|t2h2=g|t2h3=h|t2h4=i|t2h5=j}}
 |map2={{Map|team1side=red|length=24:40|winner=1}}
 |map3={{Map|finished=skip}}
}}
|M2={{Match|opponent1={{TeamOpponent|x|score=W}}|opponent2={{TeamOpponent|y|score=FF}}}}
<!-- |M3={{Match|opponent1={{TeamOpponent|ghost|score=2}}}} -->
}}'''


class Parser(unittest.TestCase):
    def test_sample(self):
        ms, stray = lw.page_matches(SAMPLE)
        self.assertEqual(stray, 0)
        self.assertEqual(len(ms), 2)  # commented-out match ignored
        m = ms[0][4]
        self.assertEqual([o['team'] for o in m['opp']], ['EVOS', 'RRQ Hoshi'])  # outer template, not the substitute
        self.assertEqual(m['date'], '2026-08-14T08:00:00Z')
        self.assertEqual([g['number'] for g in m['maps']], [1, 2])  # skipped map dropped
        self.assertEqual(ms[1][4]['opp'][0]['status'], 'walkover_W')

    def test_dates(self):
        self.assertEqual(lw.parse_date('17th October 2024 - 15:00{{abbr/SGT}}')[0], '2024-10-17T07:00:00Z')
        self.assertEqual(lw.parse_date('Sept 11, 2026 - 17:00 {{Abbr/SGT}}')[0], '2026-09-11T09:00:00Z')
        self.assertEqual(lw.parse_date('May 12, 2018')[:2], ('2018-05-12', 'day_local'))
        self.assertEqual(lw.parse_date('July 7th, 2018')[0], '2018-07-07')
        self.assertTrue(lw.parse_date('August 1, 2026 - 11:00 {{Abbr/CST}}')[2].startswith('ambiguous'))
        self.assertTrue(lw.parse_date('soon')[2].startswith('unparsed'))

    def test_classify(self):
        self.assertEqual(li.classify('MPL/Philippines/Season 6/Playoffs')['stage_type'], 'main')
        self.assertEqual(li.classify('MPL/Indonesia/Season 1/Qualifier 3')['stage_type'], 'qualifier')
        self.assertEqual(li.classify('M4 World Championship/Mekong/Playoffs')['stage_type'], 'regional_qualifier')
        self.assertEqual(li.classify('MSC/2026/Knockout Stage')['tournament'], 'MSC/2026')
        self.assertIsNone(li.classify('PVP Esports/Open/Season 3'))


@unittest.skipUnless(CACHE, 'needs the liquipedia_cache folder')
class FullImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary, cls.cov, cls.ph, cls.dex = li.main(CACHE)

    def test_every_ph_official_series_is_found(self):
        for row in self.ph:
            self.assertEqual(row['liquipedia_only'], 0, row['season'])
            self.assertEqual(row['official_only'], 0, row['season'])
            self.assertEqual(row['official_series'], row['liquipedia_series'], row['season'])

    def test_parser_agrees_with_dex_except_known_third_place(self):
        for row in self.dex:
            self.assertEqual(row['dex_only'], 0, row['tournament'])
            self.assertEqual(row['liquipedia_only'], 1 if row['tournament'] == 'MSC/2026' else 0, row['tournament'])

    def test_nothing_admitted(self):
        self.assertFalse(self.summary['admitted_to_training'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
