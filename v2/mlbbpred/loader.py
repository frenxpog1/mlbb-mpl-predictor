"""Canonical loader = research/2026-12-05_all_leagues/backtest.load (with the round 476-478 audit fixes:
no future rosters, maps_known, bo_inferred)."""
from . import paths  # noqa: F401  (sets sys.path)
import backtest as _bt
import build as _build
from common import DEV_LAST_YEAR, END_YEAR  # noqa: F401
load = _bt.load
load_series = _build.load
