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
