"""Empirical ceiling and the source of within-series correlation (2026-12-05).

For every domestic series, fit a Bradley-Terry map model on ALL OTHER maps of the same tournament (past and
future, leave-one-series-out, light ridge). That is 'perfect knowledge of season strength' measured on real data
instead of simulated. Then ask:
  * accuracy with hindsight strength (an empirical ceiling for any strength-only model);
  * is the within-series correlation of map results (rho) still there once strength is known almost perfectly?
    rho that survives = something series-specific (day form, preparation for this opponent, lineup, draft read)
    that no season-strength model can capture; rho that vanishes = it was just rating error.
"""
import collections, json, math
import numpy as np
from common import HERE, LEAGUES, events, walk_map_probs, ll
import backtest as bt


def bt_fit(pairs, teams, lam=0.5):
    idx = {t: i for i, t in enumerate(teams)}; n = len(teams)
    th = np.zeros(n)
    if not pairs:
        return {t: 0. for t in teams}
    A = np.array([idx[a] for a, b, y in pairs]); B = np.array([idx[b] for a, b, y in pairs])
    Y = np.array([y for a, b, y in pairs], float)
    for _ in range(30):
        p = 1 / (1 + np.exp(-(th[A] - th[B])))
        g = np.zeros(n); np.add.at(g, A, Y - p); np.add.at(g, B, -(Y - p)); g -= lam * th
        w = p * (1 - p); H = np.zeros((n, n))
        np.add.at(H, (A, A), w); np.add.at(H, (B, B), w); np.add.at(H, (A, B), -w); np.add.at(H, (B, A), -w)
        H += lam * np.eye(n)
        step = np.linalg.solve(H, g); th += step
        if np.abs(step).max() < 1e-8:
            break
    return {t: th[idx[t]] for t in teams}


def main():
    ev = events(); out = {}
    for lg in LEAGUES:
        prior = {e['sid']: p for e, p in walk_map_probs(ev, lg)}
        by_t = collections.defaultdict(list)
        for e in ev:
            if e['league'] == lg and e['kind'] == 'domestic' and e['day'][:4] >= '2021':
                by_t[e['tournament']].append(e)
        rows = []
        for t, ss in by_t.items():
            teams = sorted({x for e in ss for x in e['teams']})
            for e in ss:
                pairs = [(o['teams'][0], o['teams'][1], int(w == 1)) for o in ss if o is not e for w in o['maps']]
                th = bt_fit(pairs, teams)
                q = 1 / (1 + math.exp(-(th[e['teams'][0]] - th[e['teams'][1]])))
                rows.append((e, q, prior[e['sid']]))
        res = {}
        for name, k in (('walk_forward_elo', 2), ('hindsight_strength', 1)):
            r = [(e, x[k]) for x in rows for e in [x[0]]]
            r2 = [(e, p) for e, p in r if len(e['maps']) >= 2]
            same = sum(e['maps'][0] == e['maps'][1] for e, _ in r2)
            exp_same = sum(p * p + (1 - p) ** 2 for _, p in r2); var_term = sum(2 * p * (1 - p) for _, p in r2)
            dec = [(e, bt.series_p(p, e['bo'])) for e, p in r if e['s1'] != e['s2']]
            test = [(e, p) for e, p in dec if e['day'][:4] >= '2023']
            res[name] = dict(series_2023_26=len(test),
                             accuracy_2023_26=round(sum((p > .5) == (e['s1'] > e['s2']) for e, p in test) / len(test), 4),
                             log_loss_2023_26=round(sum(ll(p, e['s1'] > e['s2']) for e, p in test) / len(test), 4),
                             rho_2021_26=round((same - exp_same) / var_term, 3),
                             rho_se=round(math.sqrt(sum((p*p+(1-p)**2)*(1-p*p-(1-p)**2) for _, p in r2)) / var_term, 3))
        out[lg] = res
    (HERE / 'out_hindsight.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
