"""Map <-> series probability under first-to-n (copied from residual_margin.py, round 388; identical maths)."""
import math
from functools import lru_cache


def paths(q, n):  # list of (prob, a_maps, b_maps) for first-to-n
    out = []
    for k in range(n):
        pa = math.comb(n - 1 + k, k) * q ** n * (1 - q) ** k; pb = math.comb(n - 1 + k, k) * (1 - q) ** n * q ** k
        out += [(pa, n, k), (pb, k, n)]
    return out


def _series_p(q, n): return sum(p for p, a, b in paths(q, n) if a == n)


@lru_cache(maxsize=None)
def inv_series(p, n):
    """Map win chance q whose first-to-n series chance is p (bisection, 50 steps)."""
    lo, hi = 1e-6, 1 - 1e-6
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if _series_p(m, n) < p else (lo, m)
    return (lo + hi) / 2


FORMATS = (1, 2, 3, 5, 7)


def check_p(p, name='probability'):
    """Round 482 (audit 2): reject probabilities outside (0, 1) and non-numbers instead of silently clipping."""
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not (0. < float(p) < 1.) or p != p:
        raise ValueError(f'{name} must be strictly between 0 and 1, got {p!r}')
    return float(p)


def check_bo(bo):
    if bo not in FORMATS: raise ValueError(f'best-of must be one of {FORMATS}, got {bo!r}')
    return bo


def series_p(p, bo):
    """Canonical series win chance from a map chance p (round 482, audit 2 bug 1). Bo1 = p (the old backtest
    helper treated every non-3/5/7 format as Bo3). Bo2 = chance A wins 2-0 given the series is decided (draws 1-1 are
    not scored as wins or losses). Odd formats: first to bo//2+1. Anything else raises."""
    p = check_p(p, 'map probability'); check_bo(bo)
    if bo == 1: return p
    if bo == 2: return p * p / (p * p + (1 - p) * (1 - p))
    return _series_p(p, bo // 2 + 1)


def legal_sequence(winners, bo, s1, s2):
    """True when a list of map winners (1/2) is a possible played order for a decided Bo-n with final score s1-s2:
    counts match, nobody reached the target before the last map, and the last map was won by the series winner.
    Bo2 (draws allowed) needs exactly two maps. Round 482 (audit 2 bug 5: MPL SG S11 2026-05-24 B,B,A for 1-2)."""
    if len(winners) != s1 + s2 or winners.count(1) != s1: return False
    if bo == 2: return len(winners) == 2
    if bo not in (1, 3, 5, 7): return False
    need = bo // 2 + 1
    if max(s1, s2) != need: return False
    a = b = 0
    for i, w in enumerate(winners):
        if a >= need or b >= need: return False
        a += w == 1; b += w == 2
    return (winners[-1] == 1) == (s1 > s2)
