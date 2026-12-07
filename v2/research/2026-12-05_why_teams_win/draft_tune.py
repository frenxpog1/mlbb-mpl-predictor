"""Round 13: hero synergy and tuned memory lengths for the draft features (2026-12-05).
Features from draft_features.py (strict walk-forward). Evaluation maps and base as in round 11/12 (PH/ID/MY/SG maps
of the rolling series; base = logit(map p from pre-series ensemble) + score difference + team1 on blue).
Memory lengths (hero form half-life x counter half-life) are chosen on 2021-22 test years only (rolling fits on
earlier years), then frozen and scored on 2023-26 together with the round-11 setting (90 d / 365 d) and synergy.
"""
import collections, csv, json, math, random
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg


def fit(Z, y, lam=1e-2):
    Z = np.hstack([np.ones((len(Z), 1)), Z]); b = np.zeros(Z.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (y - p) - lam * b; H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.eye(len(b))
        b += np.linalg.solve(H, g)
    return b


def rolling(X, f, years):
    res = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        b = fit(np.array([f(x) for x in tr]), np.array([x['y'] for x in tr]))
        for x in te:
            p = 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(f(x))))); res.append(dict(t=x['t'], l=ll(p, x['y']), a=(p > .5) == x['y']))
    return res


def main():
    maps = load_maps(); side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in maps}
    ev = {e['sid']: e for e in events()}
    base = []
    with open(HERE / 'out_rolling_predictions.csv', newline='') as fh:
        for r in csv.DictReader(fh):
            e = ev[r['sid']]
            if e['bo'] not in (3, 5, 7): continue
            mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); diff = 0
            for i, w in enumerate(e['maps']):
                k = (r['sid'], i + 1)
                if k in side: base.append(dict(k=k, year=int(r['year']), t=r['tournament'], y=int(w == 1), base=[mp, diff, side[k]]))
                diff += 1 if w == 1 else -1
    def with_feat(feat):
        return [dict(x, d=feat[x['k']]) for x in base if x['k'] in feat]
    fc = lambda x: x['base'] + x['d'][:2]
    tune = {}
    for hh in (30, 60, 90, 180):
        for ph in (180, 365, 730):
            X = with_feat(walk(maps, hero_half=hh, pair_half=ph)[0])
            r = rolling(X, fc, [2021, 2022]); tune[(hh, ph)] = float(np.mean([z['l'] for z in r]))
    best = min(tune, key=tune.get)
    out = dict(tune_ll={f'{k[0]}/{k[1]}': round(v, 4) for k, v in sorted(tune.items())}, chosen=f'{best[0]}/{best[1]}', test={})
    Xr11 = with_feat(walk(maps, hero_half=90, pair_half=365)[0]); Xb = with_feat(walk(maps, hero_half=best[0], pair_half=best[1])[0])
    runs = {'base': rolling(Xr11, lambda x: x['base'], range(2023, 2027)),
            'form+counter (90/365, round 11)': rolling(Xr11, fc, range(2023, 2027)),
            f'form+counter tuned ({best[0]}/{best[1]})': rolling(Xb, fc, range(2023, 2027)),
            'tuned + synergy': rolling(Xb, lambda x: x['base'] + x['d'], range(2023, 2027))}
    for name, rows in runs.items():
        o = dict(n=len(rows), ll=round(float(np.mean([r['l'] for r in rows])), 4), acc=round(float(np.mean([r['a'] for r in rows])), 4))
        if name != 'base':
            by = collections.defaultdict(list)
            for a, b in zip(runs['base'], rows): by[a['t']].append(b['l'] - a['l'])
            rng = random.Random(8); ts = list(by)
            bs = sorted(sum(sum(by[t]) for t in s) / sum(len(by[t]) for t in s) for s in ([rng.choice(ts) for _ in ts] for _ in range(2000)))
            o['d_ll'] = round(float(np.mean([b['l'] - a['l'] for a, b in zip(runs['base'], rows)])), 4); o['ci95'] = [round(bs[50], 4), round(bs[1950], 4)]
        out['test'][name] = o
    # frozen live-draft coefficients for picks/draft_helper.py: fitted on all years, round-11 memory lengths
    b = fit(np.array([fc(x) for x in Xr11]), np.array([x['y'] for x in Xr11]))
    out['draft_model'] = dict(features=['const', 'logit_map_p_pre', 'score_diff', 'team1_blue', 'form', 'counter'],
                              coefs=[round(float(v), 4) for v in b], hero_half=90, pair_half=365, fitted_maps=len(Xr11))
    (HERE.parents[1] / 'picks/draft_model.json').write_text(json.dumps(out['draft_model'], indent=1))
    (HERE / 'out_draft_tune.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
