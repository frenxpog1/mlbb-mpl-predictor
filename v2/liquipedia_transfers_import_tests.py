"""Tests for liquipedia_transfers_import.py (2026-12-05). Run: python -I liquipedia_transfers_import_tests.py"""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import liquipedia_transfers_import as lt  # noqa: E402

PAGE = '''==September==
{{TransferRow|date_est=2025-09-03|date=2025-09-03|player1=KarlTzy|player1flag=ph|player2=Sanji|player2flag=ph
 |role1=|team1=onic ph|team2=team falcons ph|ref1={{cite web|url=x}}}}
<!-- {{TransferRow|date=2025-09-09|player1=Ghost|team1=a|team2=b}} -->
{{Transfer row|date=September 12, 2025|name=[[Kelra|Kelra]]|fromteam=[[RSG Philippines]]|toteam={{TeamShort|omega}}}}
{{TransferRow|player1=NoDate|team1=x}}
'''


class Transfers(unittest.TestCase):
    def test_parse(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'pages').mkdir()
            (Path(d) / 'pages/1.json').write_text(json.dumps(dict(title='Player Transfers/2025/September', revid=7, wikitext=PAGE)))
            (Path(d) / 'pages/2.json').write_text(json.dumps(dict(title='MPL/Philippines/Season 16', revid=1, wikitext=PAGE)))
            out = lt.OUT; lt.OUT = Path(d) / 'out'
            try:
                s = lt.main(d)
                rows = list(csv.DictReader(open(lt.OUT / 'transfers.csv', encoding='utf-8')))
            finally:
                lt.OUT = out
        self.assertEqual((s['pages'], s['rows']), (1, 3))  # commented row ignored, other prefixes ignored
        self.assertEqual((rows[0]['players'], rows[0]['from_team'], rows[0]['to_team'], rows[0]['date']),
                         ('KarlTzy|Sanji', 'onic ph', 'team falcons ph', '2025-09-03'))
        self.assertEqual((rows[1]['players'], rows[1]['from_team'], rows[1]['to_team'], rows[1]['date']),
                         ('Kelra', 'RSG Philippines', 'omega', '2025-09-12'))
        self.assertEqual(rows[2]['date'], '')
        self.assertEqual(s['checks']['row_has_date'], 'FLAG')


if __name__ == '__main__':
    unittest.main()
