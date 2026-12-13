"""Shared helpers for the 'why teams win' research round (2026-12-05).
Reuses the multi-league loader and Elo engine from ../2026-12-05_all_leagues (unchanged)."""
import collections, itertools, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '2026-12-05_all_leagues'))
sys.path.insert(0, str(HERE.parent / '2026-12-05_league_patterns'))
import backtest as bt  # noqa: E402

LEAGUES = bt.LEAGUES
# Round 476 audit fix (P0-5): year ranges no longer stop at 2026. 2019-2026 = DEVELOPMENT data (the historical
# benchmark, heavily reused, frozen after the 2026-12-13 audit). Years after DEV_LAST_YEAR are prospective.
# END_YEAR = the current UTC year (or MLBB_END_YEAR); tools/reproduce_scoreboard.py pins it to 2026.
import datetime as _dt, os as _os
DEV_LAST_YEAR = 2026
END_YEAR = int(_os.environ.get('MLBB_END_YEAR') or max(DEV_LAST_YEAR, _dt.datetime.now(_dt.timezone.utc).year))
# Own-league settings frozen in ../2026-12-05_all_leagues/results.json (chosen on 2021-22 only)
OWN = {'MPL PH': dict(k=16, regress=0.5), 'MPL ID': dict(k=16, regress=0.9),
       'MPL MY': dict(k=24, regress=0.5), 'MPL SG': dict(k=48, regress=0.9)}


def events():
    return bt.load()


def walk_map_probs(ev, league, **cfg):
    """Pre-series map win probability for team1 in each series of `league`, walk-forward by day."""
    eng = bt.Engine(scope='league', league=league, **(cfg or OWN[league]))
    out = []
    for _, g in itertools.groupby(ev, key=lambda e: e['day']):
        g = list(g)
        for e in g:
            if e['league'] == league:
                out.append((e, eng.predict(e)))
        for e in g:
            eng.update(e)
    return out


def ll(p, y):
    p = min(max(p, 1e-9), 1 - 1e-9)
    return -math.log(p if y else 1 - p)
