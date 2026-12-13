"""Round 17: calibration of the packaged live model (2026-12-05).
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
    maps = load_maps(); feat, _ = walk(maps)
    side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
    ev = {e['sid']: e for e in events()}; X = []
    for r in csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')):
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7): continue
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
    model = dict(created='2026-12-05', source='research/2026-12-05_why_teams_win/live_calibration.py', hero_half=90, pair_half=365,
                 features_without_draft=['const', 'logit_map_p_pre', 'score_diff', 'team1_blue'],
                 features_with_draft=['const', 'logit_map_p_pre', 'score_diff', 'team1_blue', 'form', 'counter'],
                 coefs_without_draft=out['without_draft']['coefs_all_years'], coefs_with_draft=out['with_draft']['coefs_all_years'],
                 test_2023_26={k: {m: out[k][m] for m in ('map_ll', 'map_acc', 'series_ll', 'series_acc')} for k in ('without_draft', 'with_draft')})
    (HERE.parents[1] / 'picks/live_model.json').write_text(json.dumps(model, indent=1))
    (HERE / 'out_live_calibration.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
