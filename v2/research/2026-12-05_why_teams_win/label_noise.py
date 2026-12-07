"""Round 371: robustness to data errors (2026-12-07). The history the models learn from is corrupted; predictions are
scored against the TRUE series results (s1/s2 untouched). Noise: (flip) each map winner flipped with prob 1/2/5/10%;
(roster) each roster player replaced by a fresh unknown id with prob 5/20%. Fixed settings (no re-tuning): own-league
Elo k=24 regress .7 with player carry; EB-Kalman scale 1 q .001 with the EB prior refit per test year on (noisy)
earlier seasons; ensemble = mean logit. Rolling 2019-26 domestic MPL, 3 seeds per level."""
import collections, copy, json, math, random
from common import HERE, LEAGUES, events, ll
import backtest as bt
import rolling_eval as RE

lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))
_fit = RE.fit_prior_before
def _safe_fit(rows, year):
    b, vh, vl = _fit(rows, year)
    if vh != vh: vh = vl
    if vl != vl: vl = vh
    return b, vh, vl
RE.fit_prior_before = _safe_fit  # an empty known/unknown bucket (heavy roster noise) falls back to the other's variance

EV = events(); want = lambda e: e['league'] in LEAGUES


def corrupt(kind, rate, seed):
    rng = random.Random(seed); out = []
    for e in EV:
        e2 = copy.copy(e)
        if kind == 'flip' and rate:
            e2['maps'] = [(3 - w) if (w in (1, 2) and rng.random() < rate) else w for w in e['maps']]
        if kind == 'roster' and rate:
            e2['players'] = [[(f'noise_{rng.random():.12f}' if (p and rng.random() < rate) else p) for p in ps] for ps in e['players']]
        out.append(e2)
    return out


def predict(ev):
    P = collections.defaultdict(dict)
    for L in LEAGUES:
        for r in bt.run(ev, bt.Engine(k=24, regress=.7, scope='league', league=L), lambda e, L=L: e['league'] == L):
            P['elo'][r['sid']] = (r['p'], r['y'], r['day'][:4])
    prow = RE.rows_with_end(ev)
    for year in RE.YEARS:
        b, vh, vl = RE.fit_prior_before(prow, year)
        for r in bt.run(ev, RE.EBKalman(prow, b, vh, vl, scale=1., q=.001), want):
            if r['day'][:4] == year: P['eb'][r['sid']] = (r['p'], r['y'])
    S = [s for s in P['eb'] if s in P['elo'] and P['elo'][s][2] >= '2019']
    res = {}
    for m in ('elo', 'eb', 'ens'):
        get = (lambda s: P['elo'][s][0]) if m == 'elo' else (lambda s: P['eb'][s][0]) if m == 'eb' else (lambda s: sg((lg(P['elo'][s][0]) + lg(P['eb'][s][0])) / 2))
        res[m] = dict(ll=sum(ll(get(s), P['eb'][s][1]) for s in S) / len(S), acc=sum((get(s) > .5) == P['eb'][s][1] for s in S) / len(S))
    res['n'] = len(S)
    return res


clean = predict(EV); out = dict(clean={k: (v if k == 'n' else {a: round(b, 4) for a, b in v.items()}) for k, v in clean.items()})
for kind, rates in (('flip', (.01, .02, .05, .10)), ('roster', (.05, .20))):
    for rate in rates:
        runs = [predict(corrupt(kind, rate, 371 + s)) for s in range(3)]
        out[f'{kind}_{rate}'] = {m: dict(d_ll=round(sum(r[m]['ll'] for r in runs) / 3 - clean[m]['ll'], 4),
                                         d_acc_pts=round(100 * (sum(r[m]['acc'] for r in runs) / 3 - clean[m]['acc']), 2),
                                         spread_ll=round(max(r[m]['ll'] for r in runs) - min(r[m]['ll'] for r in runs), 4))
                                 for m in ('elo', 'eb', 'ens')}
        print(kind, rate, out[f'{kind}_{rate}'], flush=True)
print('clean', out['clean'])
(HERE / 'out_label_noise.json').write_text(json.dumps(out, indent=1))
