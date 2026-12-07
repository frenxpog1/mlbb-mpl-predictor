"""Round 80: learned hero strengths and matchups (factorisation model) from all drafted maps (core + extra + more).
Map logit = sum_{h in A} w_h - sum_{h in B} w_h + sum_{a in A, b in B} (u_a.v_b - u_b.v_a)  (antisymmetric, rank k),
fitted by weighted L2 logistic regression (Adam, warm start) on maps strictly before each weekly cutoff, with
time-decay weights (half-life T). For each core map: s_main and s_int from the fit of its week. Live map model
(cold_start.py setup, adopted core+extra form/counter with shrink 40/10) compared with: (A) form/counter replaced by
s_main/s_int, (B) both. Hyper-parameters (T, L2) chosen on 2021-22 test years; test 2023-26; series bootstrap."""
import collections, csv, json, math, random, sys
import numpy as np
from common import HERE, ll, events
from live_states import map_p
from draft_features import load_maps, walk, lg
from live_calibration import fit
EXTRA = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06/liquipedia_extra'
MORE = HERE.parents[1] / 'data/multi_league/mac_update_2026-12-06b/liquipedia_more'
core = load_maps(); extra = load_maps(EXTRA); more = load_maps(MORE)
key = lambda m: (m['day'], tuple(sorted(m['a'])), tuple(sorted(m['b'])))
seen = set(); ALL = []
for m in core + extra + more:
    k = key(m); k2 = (k[0], k[2], k[1])
    if k in seen or k2 in seen: continue
    seen.add(k); ALL.append(m)
ALL.sort(key=lambda m: m['day'])
H = sorted({h for m in ALL for h in m['a'] + m['b']}); hid = {h: i for i, h in enumerate(H)}
DAY = np.array([m['day'] for m in ALL]); A = np.array([[hid[h] for h in m['a']] for m in ALL]); B = np.array([[hid[h] for h in m['b']] for m in ALL])
Y = np.array([m['y'] for m in ALL], float)
print('maps', len(ALL), 'heroes', len(H), flush=True)
K = 4
def team_sums(P, a, b):
    w, U, V = P
    return w[a].sum(1) - w[b].sum(1), U[a].sum(1), V[a].sum(1), U[b].sum(1), V[b].sum(1)
def parts(P, a, b):
    m, SUa, SVa, SUb, SVb = team_sums(P, a, b)
    return m, (SUa * SVb).sum(1) - (SUb * SVa).sum(1)
def scat(idx, vals, n):  # sum vals (rows) into n bins for every column of idx
    out = np.zeros((n,) + vals.shape[1:])
    for c in range(idx.shape[1]):
        if vals.ndim == 1: out += np.bincount(idx[:, c], weights=vals, minlength=n)
        else:
            for k in range(vals.shape[1]): out[:, k] += np.bincount(idx[:, c], weights=vals[:, k], minlength=n)
    return out
def train(P, idx, wt, l2, iters, st):
    a, b, y = A[idx], B[idx], Y[idx]; w, U, V = P; n = len(w)
    for _ in range(iters):
        m, SUa, SVa, SUb, SVb = team_sums((w, U, V), a, b)
        s = m + (SUa * SVb).sum(1) - (SUb * SVa).sum(1); p = 1 / (1 + np.exp(-s)); g = (p - y) * wt / wt.sum()
        gw = scat(a, g, n) - scat(b, g, n)
        gU = scat(a, g[:, None] * SVb, n) - scat(b, g[:, None] * SVa, n)
        gV = scat(b, g[:, None] * SUa, n) - scat(a, g[:, None] * SUb, n)
        gw += l2 * w; gU += l2 * U; gV += l2 * V
        for name, prm, gr in (('w', w, gw), ('U', U, gU), ('V', V, gV)):
            m_, v_ = st.setdefault(name, [np.zeros_like(prm), np.zeros_like(prm)]); m_ *= .9; m_ += .1 * gr; v_ *= .999; v_ += .001 * gr * gr
            prm -= 0.02 * m_ / (np.sqrt(v_) + 1e-8)
    return (w, U, V)
def features(T, l2):
    rng = np.random.default_rng(0); P = (np.zeros(len(H)), rng.normal(0, .01, (len(H), K)), rng.normal(0, .01, (len(H), K))); st = {}
    coreidx = {}
    for m in core: coreidx[(m['sid'], m['g'])] = m
    cdays = sorted({m['day'] for m in core if m['day'] >= 737791})  # 2021-01-01 onward
    feat = {}; start = cdays[0] - cdays[0] % 7; end = cdays[-1] + 7; first = True
    byweek = collections.defaultdict(list)
    for m in core:
        if m['day'] >= start: byweek[(m['day'] - start) // 7].append(m)
    for wk in sorted(byweek):
        cut = start + wk * 7; idx = np.where((DAY < cut) & (DAY >= cut - 4 * T))[0]
        wt = 0.5 ** ((cut - DAY[idx]) / T)
        P = train(P, idx, wt, l2, 400 if first else 30, st); first = False
        Ms = byweek[wk]; a = np.array([[hid[h] for h in m['a']] for m in Ms]); b = np.array([[hid[h] for h in m['b']] for m in Ms])
        mm, it = parts(P, a, b)
        for m, x, z in zip(Ms, mm, it): feat[(m['sid'], m['g'])] = (float(x), float(z))
    return feat
base = walk(sorted(core + extra, key=lambda m: (m['day'], m['sid'], m['g'])), shrink=(40, 10, 3))[0]
side = {(m['sid'], m['g']): (1 if m['side'] == 'blue' else -1 if m['side'] == 'red' else 0) for m in core}
ev = {e['sid']: e for e in events()}; R = list(csv.DictReader(open(HERE / 'out_rolling_predictions.csv', newline='')))
def build(fm, mode):
    X = []
    for r in R:
        e = ev[r['sid']]
        if e['bo'] not in (3, 5, 7) or int(r['year']) < 2021: continue
        mp = lg(min(max(map_p(float(r['ensemble']), e['bo']), 1e-4), 1 - 1e-4)); need = e['bo'] // 2 + 1; sa = sb = 0
        for i, w in enumerate(e['maps']):
            k = (r['sid'], i + 1)
            if k in base and k in fm and sa < need and sb < need:
                z = [mp, sa - sb, side.get(k, 0)] + ({'base': list(base[k][:2]), 'fm': list(fm[k]), 'both': list(base[k][:2]) + list(fm[k])}[mode])
                X.append(dict(sid=(r['sid'], r['year']), year=int(r['year']), y=int(w == 1), z=z))
            sa += w == 1; sb += w != 1
    return X
def roll(X, years):
    P = []
    for yr in years:
        tr = [x for x in X if x['year'] < yr]; te = [x for x in X if x['year'] == yr]
        b = fit(np.array([x['z'] for x in tr]), np.array([x['y'] for x in tr]))
        P += [(x['sid'], 1 / (1 + math.exp(-(b[0] + b[1:] @ np.array(x['z'])))), x['y']) for x in te]
    return P
mll = lambda P: sum(ll(p, y) for _, p, y in P) / len(P)
tune, test = {}, {}; FM = {}
for T in (90, 180):
    for l2 in (1e-3, 1e-2):
        FM[(T, l2)] = features(T, l2); print('fit', T, l2, flush=True)
# training years for the live model need >= 1 earlier year with fm features (2021+): tune on 2022 only
for (T, l2), fm in FM.items():
    for mode in ('fm', 'both'):
        X = build(fm, mode); k = f'{mode}/T{T}/l2{l2}'; tune[k] = round(mll(roll(X, (2022,))), 5); test[k] = roll(X, range(2023, 2027)); print(k, tune[k], round(mll(test[k]), 5), flush=True)
Xb = build(next(iter(FM.values())), 'base'); tune['base'] = round(mll(roll(Xb, (2022,))), 5); test['base'] = roll(Xb, range(2023, 2027))
best = min((k for k in tune if k != 'base'), key=tune.get)
def cmp(a, b):
    by = collections.defaultdict(list)
    for (s, pa, y), (_, pb, _) in zip(test[a], test[b]): by[s].append(ll(pb, y) - ll(pa, y))
    rng = random.Random(80); ids = list(by)
    bs = sorted(sum(sum(by[s]) for s in c) / sum(len(by[s]) for s in c) for c in ([rng.choice(ids) for _ in ids] for _ in range(1000)))
    n = sum(len(v) for v in by.values()); return dict(d_ll=round(sum(sum(v) for v in by.values()) / n, 5), ci95=[round(bs[25], 5), round(bs[975], 5)])
acc = lambda P: round(sum((p > .5) == y for _, p, y in P) / len(P), 4)
out = dict(maps=len(ALL), heroes=len(H), tune_2022=tune, chosen=best, test_ll={k: round(mll(v), 5) for k, v in test.items()},
           test_acc={k: acc(v) for k, v in test.items()}, chosen_vs_base=cmp('base', best),
           both_best_vs_base=cmp('base', min((k for k in tune if k.startswith('both')), key=tune.get)))
(HERE / 'out_hero_fm.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
