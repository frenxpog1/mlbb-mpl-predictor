"""Does strength move inside a season enough to matter? Hindsight Bradley-Terry with maps weighted by closeness in
time to the series being scored (leave-one-series-out, same tournament). If a local-in-time hindsight beats the
whole-season hindsight, short-term form is real and worth tracking; if not, season strength is the whole story."""
import collections, datetime as dt, json, math
import numpy as np
from common import HERE, LEAGUES, events, ll
import backtest as bt


def fit(A, B, Y, W, n, lam=0.5):
    th = np.zeros(n)
    for _ in range(30):
        p = 1 / (1 + np.exp(-(th[A] - th[B]))); r = W * (Y - p); w = W * p * (1 - p)
        g = np.zeros(n); np.add.at(g, A, r); np.add.at(g, B, -r); g -= lam * th
        H = np.zeros((n, n)); np.add.at(H, (A, A), w); np.add.at(H, (B, B), w); np.add.at(H, (A, B), -w); np.add.at(H, (B, A), -w)
        H += lam * np.eye(n); s = np.linalg.solve(H, g); th += s
        if np.abs(s).max() < 1e-8: break
    return th


def main():
    ev = events(); out = {}
    D = lambda s: dt.date.fromisoformat(s)
    for lg in LEAGUES:
        by_t = collections.defaultdict(list)
        for e in ev:
            if e['league'] == lg and e['kind'] == 'domestic' and e['day'][:4] >= '2023':
                by_t[e['tournament']].append(e)
        res = {}
        for tau in (None, 60, 30, 14):
            acc = lls = n = 0
            for t, ss in by_t.items():
                teams = sorted({x for e in ss for x in e['teams']}); idx = {x: i for i, x in enumerate(teams)}
                for e in ss:
                    if e['s1'] == e['s2']: continue
                    A, B, Y, W = [], [], [], []
                    for o in ss:
                        if o is e: continue
                        w = 1. if tau is None else math.exp(-abs((D(o['day']) - D(e['day'])).days) / tau)
                        for m in o['maps']:
                            A.append(idx[o['teams'][0]]); B.append(idx[o['teams'][1]]); Y.append(m == 1); W.append(w)
                    th = fit(np.array(A), np.array(B), np.array(Y, float), np.array(W), len(teams))
                    q = bt.series_p(1 / (1 + math.exp(-(th[idx[e['teams'][0]]] - th[idx[e['teams'][1]]]))), e['bo'])
                    y = e['s1'] > e['s2']; acc += (q > .5) == y; lls += ll(q, y); n += 1
            res['season' if tau is None else f'tau_{tau}d'] = dict(n=n, accuracy=round(acc / n, 4), log_loss=round(lls / n, 4))
        out[lg] = res
    (HERE / 'out_hindsight_local.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
