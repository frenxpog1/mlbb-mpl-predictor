"""Bayesian (Kalman) team strength for every league, seeded from players (2026-12-05).

Why this model: the hindsight study showed (a) maps inside a series are independent once true strength is known,
(b) strength barely moves inside a season, and (c) most reducible error is early in a season. So the job is
estimating a near-constant strength from little data, which is exactly what a Bayesian filter with an honest prior
uncertainty does: learn fast when unsure (season start, new roster), slow when sure.

State per team-tournament: mean m and variance v on the logit scale. Map update: extended Kalman step for a
logistic observation. Daily drift q. Prior at a team's first appearance: m0 = regress * mean of its players' carried
means (needs >= 3 known players), v0 = v_known + v_unknown * share of unknown players. Carried values are written
only by domestic leagues (see carry_fix.py). Prediction uses the variance-adjusted logistic
p = sigmoid(d / sqrt(1 + pi*(va+vb)/8)).
"""
import collections, datetime as dt, itertools, json, math, random
from common import HERE, LEAGUES, events, ll, END_YEAR
import backtest as bt


def sig(x):
    return 1 / (1 + math.exp(-x))


class Kalman:
    def __init__(self, regress=0.7, v_known=0.15, v_unknown=0.5, q=0.0005, league=None, domestic_carry=True):
        self.regress, self.vk, self.vu, self.q, self.league = regress, v_known, v_unknown, q, league
        self.m, self.v, self.last = {}, {}, {}
        self.carry = {}

    def uses(self, e):
        return self.league is None or e['league'] == self.league

    def _init(self, e, i):
        t = e['teams'][i]
        if t in self.m:
            gap = (dt.date.fromisoformat(e['day']) - self.last[t]).days
            self.v[t] += self.q * max(gap, 0); self.last[t] = dt.date.fromisoformat(e['day'])
            return
        ps = e['players'][i]; known = [self.carry[p] for p in ps if p in self.carry]
        n = max(len(ps), 5)
        if len(known) >= 3:
            self.m[t] = self.regress * sum(known) / len(known)
            self.v[t] = self.vk + self.vu * (1 - len(known) / n)
        else:
            self.m[t], self.v[t] = 0., self.vk + self.vu
        self.last[t] = dt.date.fromisoformat(e['day'])

    def predict(self, e):
        for i in (0, 1): self._init(e, i)
        a, b = e['teams']
        return sig((self.m[a] - self.m[b]) / math.sqrt(1 + math.pi * (self.v[a] + self.v[b]) / 8))

    def update(self, e):
        if not self.uses(e):
            return
        for i in (0, 1): self._init(e, i)
        a, b = e['teams']
        if e.get('maps_known', True):
            for w in e['maps']:
                p = sig(self.m[a] - self.m[b]); h = p * (1 - p)
                S = h * h * (self.v[a] + self.v[b]) + h
                r = (w == 1) - p
                ka, kb = self.v[a] * h / S, self.v[b] * h / S
                self.m[a] += ka * r; self.m[b] -= kb * r
                self.v[a] -= self.v[a] ** 2 * h * h / S; self.v[b] -= self.v[b] ** 2 * h * h / S
        else:
            # Audit fix (round 476): map order unknown -> order-independent update. Probability frozen at the
            # pre-series value; variance steps do not depend on outcomes, so the mean moves by the average gain
            # times the summed residual (same total for every order of the same map counts).
            p = sig(self.m[a] - self.m[b]); h = p * (1 - p); ga = gb = 0.; va, vb = self.v[a], self.v[b]
            for _ in e['maps']:
                S = h * h * (va + vb) + h; ga += va * h / S; gb += vb * h / S
                va -= va ** 2 * h * h / S; vb -= vb ** 2 * h * h / S
            n = max(1, len(e["maps"])); r = sum((w == 1) - p for w in e["maps"])
            self.m[a] += ga / n * r; self.m[b] -= gb / n * r; self.v[a], self.v[b] = va, vb
        if e['kind'] == 'domestic':
            for i in (0, 1):
                for p in e['players'][i]:
                    self.carry[p] = self.m[e['teams'][i]]


GRID = [dict(regress=r, v_known=vk, v_unknown=vu, q=q) for r in (0.5, 0.7, 0.9) for vk in (0.05, 0.15, 0.3)
        for vu in (0.2, 0.5) for q in (0, 0.001, 0.003)]


def paired(a, b, rng=None):
    """mean log-loss difference b - a over shared series, 95% bootstrap CI and accuracy difference."""
    rng = rng or random.Random(20261205)
    ids = sorted(set(a) & set(b))
    d = [ll(b[s]['p'], b[s]['y']) - ll(a[s]['p'], a[s]['y']) for s in ids]
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
    acc = sum(((b[s]['p'] > .5) == b[s]['y']) - ((a[s]['p'] > .5) == a[s]['y']) for s in ids) / len(ids)
    p_two = 2 * min(sum(x <= 0 for x in bs), sum(x >= 0 for x in bs)) / len(bs)
    return dict(n=len(ids), d_ll=round(sum(d) / len(d), 4), ci95=[round(bs[49], 4), round(bs[1949], 4)],
                d_acc_pts=round(100 * acc, 1), p_boot=round(p_two, 3))


def main():
    ev = events(); out = {}
    T21, T23 = (lambda r: '2021' <= r['day'][:4] <= '2022'), (lambda r: r['day'][:4] >= '2023')
    for lg in LEAGUES:
        want = lambda e, lg=lg: e['league'] == lg
        res_k, rows_k = bt.tune_eval(ev, lambda c, lg=lg: Kalman(league=None, **c), GRID, want, T21, T23)
        from common import OWN
        res_e, rows_e = bt.tune_eval(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), [OWN[lg]], want, T21, T23)
        A = {r['sid']: r for r in rows_e if T23(r)}; B = {r['sid']: r for r in rows_k if T23(r)}
        out[lg] = dict(elo_own=res_e['test'], kalman_all_leagues=res_k, vs_elo=paired(A, B))
        print(lg, out[lg], flush=True)
    (HERE / 'out_kalman_ml.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
