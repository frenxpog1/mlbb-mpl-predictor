"""Tests for liquipedia_identity.py (2026-12-05). Run: python -I liquipedia_identity_tests.py [identity cache folder]"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import liquipedia_identity as li  # noqa: E402

CACHE = sys.argv.pop(1) if len(sys.argv) > 1 else None


def link(key, cards):
    series = [dict(status='played', tournament='T', team1_key=key, team2_key='zzz')]
    rosters = [dict(tournament='T', team=c) for c in cards]
    return {r['team_key']: (r['roster_card'], r['method']) for r in li.team_links(series, rosters)}[key]


class TeamLinks(unittest.TestCase):
    S7 = ['ONIC Philippines', 'Omega Esports', 'Nexplay Solid', 'Aura PH', 'Work-Auster Force', 'Execration']

    def test_known_good(self):
        self.assertEqual(link('blck', ['Blacklist International', 'Bren Esports'])[0], 'Blacklist International')
        self.assertEqual(link('onic ph', ['FNATIC Onic PH', 'Omega Esports'])[0], 'FNATIC Onic PH')
        self.assertEqual(link('waf', self.S7)[0], 'Work-Auster Force')
        self.assertEqual(link('ap.bren', ['Falcons AP.Bren', 'Blacklist International'])[0], 'Falcons AP.Bren')

    def test_rejects_scattered_letters(self):
        self.assertEqual(link('lpe', self.S7)[0], '')  # S7 Laus Playbook is not ONIC Philippines

    def test_ambiguous_stays_unlinked(self):
        self.assertEqual(link('obs', ['Obsidian Gaming', 'Obsidian Raven', 'Obsidian Vanity'])[0], '')


@unittest.skipUnless(CACHE, 'needs the identity cache folder')
class Full(unittest.TestCase):
    def test_summary(self):
        s = li.main(CACHE)
        self.assertFalse(s['admitted_to_training'])
        self.assertGreater(s['series_with_both_rosters'] / s['main_stage_series'], 0.7)


if __name__ == '__main__':
    unittest.main(verbosity=2)
