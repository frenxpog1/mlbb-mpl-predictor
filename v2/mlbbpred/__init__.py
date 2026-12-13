"""mlbbpred: one import point for the canonical prediction code (round 479, audit P1 'consolidate engines').

    import mlbbpred as mp
    ev = mp.load()                          # series events (audit-fixed loader)
    mp.Engine, mp.Kalman, mp.EBKalman       # rating engines used by the scoreboard
    mp.series_p, mp.inv_series              # map <-> series probability
    mp.cluster_test, mp.holm, mp.label      # prospective acceptance test
    mp.run_frozen(...)                      # md5-checked execution of a byte-frozen pre-registered script

Research scripts under research/ are history; new code should import from here. The old modules still work and the
objects here ARE those objects (re-exports), so results are identical."""
from .paths import V, RD
from .loader import load, load_series, DEV_LAST_YEAR, END_YEAR
from .engines import Engine, Kalman, EBKalman, expect, series_p, StackElo, DUR
from .probability import inv_series, paths
from .prospective import cluster_test, holm, label, MIN_CLUSTERS
from .frozen import run_frozen, FROZEN
