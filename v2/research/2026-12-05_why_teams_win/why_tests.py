"""Sanity tests for the 'why teams win' round. Run: python -I why_tests.py"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import math, random
from hindsight import bt_fit
from kalman_ml import Kalman
import backtest as bt


def test_bt_recovers_order():
    rng = random.Random(1); true = {'a': 1., 'b': 0., 'c': -1.}; pairs = []
    for _ in range(3000):
        x, y = rng.sample(list(true), 2); p = 1 / (1 + math.exp(-(true[x] - true[y])))
        pairs.append((x, y, int(rng.random() < p)))
    th = bt_fit(pairs, sorted(true), lam=0.01)
    assert th['a'] > th['b'] > th['c'] and abs((th['a'] - th['c']) - 2) < 0.3


def test_kalman_learns_and_shrinks_variance():
    k = Kalman(regress=0.5, v_known=0.15, v_unknown=0.5, q=0)
    e = dict(day='2025-01-01', teams=['t|a', 't|b'], players=[[], []], maps=[1, 1, 1], kind='domestic', league='X')
    p0 = k.predict(e); v0 = k.v['t|a']; k.update(e)
    assert abs(p0 - .5) < 1e-9 and k.predict(dict(e, day='2025-01-02')) > .6 and k.v['t|a'] < v0


def test_no_future_in_walk_forward():
    # predictions in a day are made before any update of that day
    ev = [dict(day='2025-01-01', order=0, sid='s1', teams=['t|a', 't|b'], players=[[], []], maps=[1, 1], kind='domestic',
               league='L', s1=2, s2=0, bo=3, season='1', homes=['L', 'L'], tournament='t'),
          dict(day='2025-01-01', order=1, sid='s2', teams=['t|a', 't|b'], players=[[], []], maps=[1, 1], kind='domestic',
               league='L', s1=2, s2=0, bo=3, season='1', homes=['L', 'L'], tournament='t')]
    rows = bt.run(ev, Kalman(), lambda e: True)
    assert all(abs(r['p'] - .5) < 1e-9 for r in rows)


if __name__ == '__main__':
    for f in (test_bt_recovers_order, test_kalman_learns_and_shrinks_variance, test_no_future_in_walk_forward):
        f(); print('ok', f.__name__)
