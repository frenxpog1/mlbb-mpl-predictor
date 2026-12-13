import sys
from pathlib import Path
V = Path(__file__).resolve().parents[1]
RD = V / 'research' / '2026-12-05_why_teams_win'
for p in (RD, V / 'research' / '2026-12-05_all_leagues', V / 'research' / '2026-12-05_league_patterns', V / 'tools'):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
