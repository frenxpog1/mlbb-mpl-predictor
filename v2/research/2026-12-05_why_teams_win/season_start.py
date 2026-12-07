"""Round 2: how much of a season's strength is knowable at season start, and an empirical-Bayes prior (2026-12-05).

1. Prior quality: regress each team's season strength (hindsight BT) on its players' previous-team strengths
   (core / solo mover / import, portability.py) fitted on seasons starting before 2023; report R^2 on 2023-26.
   1 - R^2 = share of season strength that results-only data cannot know before a ball is played.
2. EB-Kalman: Kalman filter whose starting mean = that regression, starting variance = its residual variance
   (separately for teams with mostly known vs mostly unknown players). Only the daily drift q and a variance scale
   are tuned (2021-22); scored on 2023-26 against the round-1 Kalman and own-league Elo.
Leakage: a player's previous strength is used only if that tournament ended before the new one starts.
"""
import collections, datetime as dt, itertools, json, math
import numpy as np
from common import HERE, LEAGUES, OWN, events, ll
from portability import strengths
from kalman_ml import Kalman, paired, sig
import backtest as bt


def rows_with_end(ev):
    S, start, league, roster = strengths(ev)
    end = collections.defaultdict(str)
    for e in ev:
        if e['kind'] == 'domestic': end[e['tournament']] = max(end[e['tournament']], e['day'])
    tt = lambda x: x.split('|')[0]
    order = sorted(S, key=lambda x: start[tt(x)]); hist = collections.defaultdict(list); rows = {}
    for x in order:
        t = tt(x); ps = [p for p in roster[x] if p]
        prev = {}
        for p in ps:
            ok = [y for y in hist[p] if end[tt(y)] < start[t]]
            if ok: prev[p] = ok[-1]
        grp = collections.Counter(prev.values()); f = dict(core=0., mover=0., imp=0.); known = 0
        for p, y in prev.items():
            k = 'imp' if league[tt(y)] != league[t] else ('core' if grp[y] >= 3 else 'mover')
            f[k] += S[y]; known += 1
        n = max(len(ps), 5)
        rows[x] = dict(team=x, league=league[t], start=start[t], y=S[x], known=known / n, **{k: v / n for k, v in f.items()})
        for p in ps: hist[p].append(x)
    return rows


def fit_prior(rows):
    tr = [r for r in rows.values() if '2017' <= r['start'][:4] <= '2022']
    X = np.array([[r['core'], r['mover'], r['imp'], 1.] for r in tr]); Y = np.array([r['y'] for r in tr])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b
    hi = np.array([r['known'] >= .6 for r in tr])
    return b, float(np.var(res[hi])), float(np.var(res[~hi]))


def r2(rows, b, sel):
    R = [r for r in rows.values() if sel(r)]
    Y = np.array([r['y'] for r in R]); P = np.array([b @ [r['core'], r['mover'], r['imp'], 1.] for r in R])
    return dict(teams=len(R), r2=round(1 - float(np.var(Y - P)) / float(np.var(Y)), 3))


class EBKalman(Kalman):
    def __init__(self, prior, b, v_hi, v_lo, scale=1., q=0., **kw):
        super().__init__(q=q, **kw); self.prior, self.b, self.vh, self.vl, self.scale = prior, b, v_hi, v_lo, scale

    def _init(self, e, i):
        t = e['teams'][i]
        if t in self.m:
            return super()._init(e, i)
        r = self.prior.get(t)
        if r is None:
            self.m[t], self.v[t] = 0., self.scale * self.vl
        else:
            self.m[t] = float(self.b @ [r['core'], r['mover'], r['imp'], 1.]) - self.b[3]
            self.v[t] = self.scale * (self.vh if r['known'] >= .6 else self.vl)
        self.last[t] = dt.date.fromisoformat(e['day'])


def main():
    ev = events(); rows = rows_with_end(ev); b, vh, vl = fit_prior(rows)
    out = dict(prior_coefs=dict(zip(['core', 'mover', 'import', 'const'], [round(float(x), 3) for x in b])),
               prior_resid_var=dict(mostly_known=round(vh, 3), mostly_unknown=round(vl, 3)),
               prior_r2_test_2023_26={lg: r2(rows, b, lambda r, lg=lg: r['league'] == lg and r['start'][:4] >= '2023') for lg in LEAGUES})
    T21, T23 = (lambda r: '2021' <= r['day'][:4] <= '2022'), (lambda r: r['day'][:4] >= '2023')
    grid = [dict(scale=s, q=q) for s in (0.5, 1, 1.5, 2) for q in (0, 0.001, 0.003)]
    k1 = json.loads((HERE / 'out_kalman_ml.json').read_text())
    out['leagues'] = {}
    for lg in LEAGUES:
        want = lambda e, lg=lg: e['league'] == lg
        res, rws = bt.tune_eval(ev, lambda c: EBKalman(rows, b, vh, vl, **c), grid, want, T21, T23)
        _, rk = bt.tune_eval(ev, lambda c: Kalman(**c), [k1[lg]['kalman_all_leagues']['settings']], want, T21, T23)
        _, re_ = bt.tune_eval(ev, lambda c, lg=lg: bt.Engine(scope='league', league=lg, **c), [OWN[lg]], want, T21, T23)
        A = {r['sid']: r for r in re_ if T23(r)}; K = {r['sid']: r for r in rk if T23(r)}; B = {r['sid']: r for r in rws if T23(r)}
        out['leagues'][lg] = dict(eb_kalman=res, vs_elo=paired(A, B), vs_round1_kalman=paired(K, B))
        print(lg, out['leagues'][lg], flush=True)
    (HERE / 'out_season_start.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('prior_coefs', 'prior_resid_var', 'prior_r2_test_2023_26')}, indent=1))


if __name__ == '__main__':
    main()
