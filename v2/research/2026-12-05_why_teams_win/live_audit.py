"""Round 77 audit copy of live_calibration.py (round 17): same test, three variants of hero stats: core-only shrink 5/3
(round 17), core+extra 5/3 (round 53), core+extra 40/10 (round 73, adopted). Writes out_live_audit.json only.
Original docstring:
Map model before each map: logit(map p from pre-series ensemble) + score difference + team1 on blue
(+ draft form + counter when the draft is known). Series chance from the map chance and independent later maps.
Rolling fits (train on earlier years, test 2023-26). Reliability bins (predicted vs actual) for:
  map chance without draft, map chance with draft, series chance after each draft.
Also writes picks/live_model.json: coefficients fitted on all years, for both variants.
"""
import collections, csv, json, math
import numpy as np
from common import HERE, ll, events, END_YEAR
from live_states import map_p, win_from
from draft_features import load_maps, walk, lg


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def bins(ps, ys):
    out = []
    for lo in np.arange(0, 1, .1):
        idx = [i for i, p in enumerate(ps) if lo <= p < lo + .1]
        if len(idx) >= 20:
            out.append(dict(bin=f'{lo:.1f}-{lo + .1:.1f}', n=len(idx), predicted=round(float(np.mean([ps[i] for i in idx])), 3),
                            actual=round(float(np.mean([ys[i] for i in idx])), 3)))
    ece = sum(b['n'] * abs(b['predicted'] - b['actual']) for b in out) / max(1, sum(b['n'] for b in out))
    return dict(bins=out, mean_abs_gap=round(ece, 4))


def main():
    import sys
    EX = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
    maps = load_maps(); allm = sorted(maps + load_maps(EX), key=lambda m: (m['day'], m['sid'], m['g']))
    variant = sys.argv[1]
    feat = {'core5': lambda: walk(maps)[0], 'all5': lambda: walk(allm)[0], 'all40': lambda: walk(allm, shrink=(40, 10, 3))[0]}[variant]()
    side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
    ev = {e['sid']: e for e in events()}; X = []
    for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7) or not e.get('maps_known', True): continue  # audit fix R476: order unknown
        mpp = map_p(float(r['ensemble']), e['bo']); mp = lg(min(max(mpp, 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in feat and sa < need and sb < need:
                X.append(dict(year=int(r['year']), y=int(w == 1), sy=int(r['y']), pm=mpp, na=need - sa, nb=need - sb,
                              nod=[mp, sa - sb, side.get(k, 0)], dr=[mp, sa - sb, side.get(k, 0)] + feat[k][:2]))
            sa += w == 1; sb += w != 1
    out = {}
    for name in ('nod', 'dr'):
        P, Y, SP, SY = [], [], [], []
        for yr in range(2023, END_YEAR + 1):  # R476: was 2027
            tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
            b = fit(np.array([x[name] for x in tr]), np.array([x['y'] for x in tr]))
            for x in te:
                p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x[name]))))
                s = p * win_from(x['pm'], x['na'] - 1, x['nb']) + (1 - p) * win_from(x['pm'], x['na'], x['nb'] - 1)
                P.append(p); Y.append(x['y']); SP.append(s); SY.append(x['sy'])
        label = 'without_draft' if name == 'nod' else 'with_draft'
        out[label] = dict(n=len(P), map_ll=round(float(np.mean([ll(p, y) for p, y in zip(P, Y)])), 4),
                          map_acc=round(float(np.mean([(p > .5) == y for p, y in zip(P, Y)])), 4), map_calibration=bins(P, Y),
                          series_ll=round(float(np.mean([ll(min(max(p, 1e-6), 1 - 1e-6), y) for p, y in zip(SP, SY)])), 4),
                          series_acc=round(float(np.mean([(p > .5) == y for p, y in zip(SP, SY)])), 4), series_calibration=bins(SP, SY))
        b = fit(np.array([x[name] for x in X]), np.array([x['y'] for x in X]))
        out[label]['coefs_all_years'] = [round(float(v), 4) for v in b]
    out = {k: {m: out[k][m] for m in ('n', 'map_ll', 'map_acc', 'series_ll', 'series_acc')} for k in out}
    import json as _j
    p = HERE / 'out_live_audit.json'; d = _j.loads(p.read_text()) if p.exists() else {}; d[variant] = out; p.write_text(_j.dumps(d, indent=1)); print(variant, _j.dumps(out))


if __name__ == '__main__':
    main()
